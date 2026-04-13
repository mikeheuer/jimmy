import SwiftUI

struct SettingsView: View {
    @EnvironmentObject var appState: AppState
    @State private var serverStatus: StatusResponse?

    var body: some View {
        ScrollView {
            VStack(spacing: 24) {
                SystemDirectiveSection()
                ConnectionSection(serverStatus: $serverStatus)
                MCPServersSection(serverStatus: $serverStatus)
                WorkspacesSection()
                AboutSection()
            }
            .padding()
        }
        .task {
            await loadStatus()
            await appState.refreshWorkspaces()
        }
    }

    func loadStatus() async {
        do {
            serverStatus = try await appState.apiClient.getStatus()
        } catch {}
    }
}

// MARK: - System Directive

struct SystemDirectiveSection: View {
    @EnvironmentObject var appState: AppState

    var body: some View {
        SettingsCard(title: "System Directive", icon: "text.badge.star") {
            VStack(alignment: .leading, spacing: 8) {
                Text("This directive is sent with every conversation to guide Jim's behavior.")
                    .font(.caption)
                    .foregroundColor(.secondary)

                TextEditor(text: $appState.systemDirective)
                    .font(.body)
                    .frame(minHeight: 100, maxHeight: 200)
                    .padding(8)
                    .background(Color(.textBackgroundColor))
                    .clipShape(RoundedRectangle(cornerRadius: 8))

                HStack {
                    Button("Reset to Default") {
                        appState.systemDirective = "You are Jimmy, a world-class Chief of Staff AI for a CIO executive. Be thorough, executive-level, and actionable in all responses."
                    }
                    .controlSize(.small)
                    Spacer()
                    Text("\(appState.systemDirective.count) characters")
                        .font(.caption2)
                        .foregroundColor(.secondary)
                }
            }
        }
    }
}

// MARK: - Connection

struct ConnectionSection: View {
    @EnvironmentObject var appState: AppState
    @Binding var serverStatus: StatusResponse?

    var body: some View {
        SettingsCard(title: "Connection", icon: "network") {
            VStack(spacing: 12) {
                HStack {
                    Text("Backend")
                    Spacer()
                    HStack(spacing: 6) {
                        Circle()
                            .fill(appState.isConnected ? Color.green : Color.red)
                            .frame(width: 8, height: 8)
                        Text(appState.isConnected ? "Connected" : "Disconnected")
                    }
                }

                if let status = serverStatus {
                    HStack {
                        Text("Provider")
                        Spacer()
                        Text(status.provider.capitalized)
                            .foregroundColor(.secondary)
                    }
                    HStack {
                        Text("Model")
                        Spacer()
                        Text(status.model)
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }
                    HStack {
                        Text("QA Model")
                        Spacer()
                        Text(status.qaModel)
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }
                    HStack {
                        Text("Agents")
                        Spacer()
                        Text("\(status.agentCount)")
                            .foregroundColor(.secondary)
                    }
                    HStack {
                        Text("Memory Entries")
                        Spacer()
                        Text("\(status.memoryEntries)")
                            .foregroundColor(.secondary)
                    }
                }

                Button("Reconnect") {
                    Task { await appState.checkConnection() }
                }
                .controlSize(.small)
            }
        }
    }
}

// MARK: - MCP Servers

struct MCPServersSection: View {
    @EnvironmentObject var appState: AppState
    @Binding var serverStatus: StatusResponse?
    @State private var showingAddServer = false
    @State private var newServerName = ""
    @State private var newServerCommand = ""
    @State private var newServerArgs = ""

    var body: some View {
        SettingsCard(title: "MCP Servers", icon: "server.rack") {
            VStack(alignment: .leading, spacing: 12) {
                Text("MCP servers provide Jim with access to your calendar, email, messages, and other data sources.")
                    .font(.caption)
                    .foregroundColor(.secondary)

                if appState.mcpServers.isEmpty {
                    Text("No MCP servers connected")
                        .foregroundColor(.secondary)
                        .font(.subheadline)
                } else {
                    ForEach(appState.mcpServers) { server in
                        HStack {
                            Image(systemName: "circle.fill")
                                .font(.caption2)
                                .foregroundColor(server.status == "connected" ? .green : .red)
                            Text(server.name)
                                .font(.subheadline)
                            Spacer()
                            Text(server.status)
                                .font(.caption)
                                .foregroundColor(.secondary)
                        }
                    }
                }

                Divider()

                if showingAddServer {
                    VStack(alignment: .leading, spacing: 8) {
                        TextField("Server name (e.g. calendar)", text: $newServerName)
                            .textFieldStyle(.roundedBorder)
                        TextField("Command (e.g. node, npx)", text: $newServerCommand)
                            .textFieldStyle(.roundedBorder)
                        TextField("Arguments (comma-separated)", text: $newServerArgs)
                            .textFieldStyle(.roundedBorder)
                        HStack {
                            Button("Cancel") {
                                showingAddServer = false
                                newServerName = ""
                                newServerCommand = ""
                                newServerArgs = ""
                            }
                            .controlSize(.small)
                            Button("Add") {
                                let args = newServerArgs.split(separator: ",").map { $0.trimmingCharacters(in: .whitespaces) }
                                Task {
                                    try? await appState.apiClient.addMCPServer(
                                        name: newServerName,
                                        command: newServerCommand,
                                        args: args
                                    )
                                    await appState.refreshStatus()
                                }
                                showingAddServer = false
                                newServerName = ""
                                newServerCommand = ""
                                newServerArgs = ""
                            }
                            .controlSize(.small)
                            .disabled(newServerName.isEmpty || newServerCommand.isEmpty)
                        }
                    }
                } else {
                    Button("Add MCP Server") {
                        showingAddServer = true
                    }
                    .controlSize(.small)
                }
            }
        }
    }
}

// MARK: - Workspaces

struct WorkspacesSection: View {
    @EnvironmentObject var appState: AppState
    @State private var showingAddWorkspace = false
    @State private var newWorkspacePath = ""
    @State private var newWorkspaceAlias = ""

    var body: some View {
        SettingsCard(title: "Working Folders", icon: "folder.badge.gearshape") {
            VStack(alignment: .leading, spacing: 12) {
                Text("Working folders give Jim access to your documents. If a folder contains a CLAUDE.md file, those instructions guide Jim's behavior.")
                    .font(.caption)
                    .foregroundColor(.secondary)

                if appState.workspaces.isEmpty {
                    Text("No working folders configured")
                        .foregroundColor(.secondary)
                        .font(.subheadline)
                } else {
                    ForEach(appState.workspaces) { ws in
                        HStack {
                            VStack(alignment: .leading, spacing: 2) {
                                HStack(spacing: 4) {
                                    Text(ws.alias)
                                        .font(.subheadline)
                                        .fontWeight(.medium)
                                    if ws.hasInstructions {
                                        Text("CLAUDE.md")
                                            .font(.caption2)
                                            .padding(.horizontal, 4)
                                            .padding(.vertical, 1)
                                            .background(Color.green.opacity(0.2))
                                            .clipShape(Capsule())
                                    }
                                }
                                Text(ws.path)
                                    .font(.caption)
                                    .foregroundColor(.secondary)
                                    .lineLimit(1)
                                Text("\(ws.fileCount) files")
                                    .font(.caption2)
                                    .foregroundColor(.secondary)
                            }
                            Spacer()
                            Button(action: {
                                Task { await appState.removeWorkspace(alias: ws.alias) }
                            }) {
                                Image(systemName: "trash")
                                    .foregroundColor(.red)
                            }
                            .buttonStyle(.borderless)
                        }
                    }
                }

                Divider()

                if showingAddWorkspace {
                    VStack(alignment: .leading, spacing: 8) {
                        HStack {
                            TextField("Folder path", text: $newWorkspacePath)
                                .textFieldStyle(.roundedBorder)
                            Button("Browse") {
                                let panel = NSOpenPanel()
                                panel.canChooseFiles = false
                                panel.canChooseDirectories = true
                                panel.allowsMultipleSelection = false
                                if panel.runModal() == .OK, let url = panel.url {
                                    newWorkspacePath = url.path
                                    if newWorkspaceAlias.isEmpty {
                                        newWorkspaceAlias = url.lastPathComponent
                                    }
                                }
                            }
                            .controlSize(.small)
                        }
                        TextField("Alias (optional)", text: $newWorkspaceAlias)
                            .textFieldStyle(.roundedBorder)
                        HStack {
                            Button("Cancel") {
                                showingAddWorkspace = false
                                newWorkspacePath = ""
                                newWorkspaceAlias = ""
                            }
                            .controlSize(.small)
                            Button("Add Folder") {
                                Task {
                                    await appState.addWorkspace(
                                        path: newWorkspacePath,
                                        alias: newWorkspaceAlias.isEmpty ? nil : newWorkspaceAlias
                                    )
                                }
                                showingAddWorkspace = false
                                newWorkspacePath = ""
                                newWorkspaceAlias = ""
                            }
                            .controlSize(.small)
                            .disabled(newWorkspacePath.isEmpty)
                        }
                    }
                } else {
                    Button("Add Working Folder") {
                        showingAddWorkspace = true
                    }
                    .controlSize(.small)
                }
            }
        }
    }
}

// MARK: - About

struct AboutSection: View {
    var body: some View {
        SettingsCard(title: "About", icon: "info.circle") {
            VStack(spacing: 8) {
                LabeledContent("Version", value: "0.1.0")
                LabeledContent("App", value: "Jimmy — Chief of Staff")
            }
        }
    }
}

// MARK: - Shared Card

struct SettingsCard<Content: View>: View {
    let title: String
    let icon: String
    @ViewBuilder let content: () -> Content

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                Image(systemName: icon)
                    .foregroundColor(.accentColor)
                Text(title)
                    .font(.headline)
                Spacer()
            }
            Divider()
            content()
        }
        .padding()
        .background(.background)
        .clipShape(RoundedRectangle(cornerRadius: 12))
        .shadow(color: .black.opacity(0.05), radius: 5, y: 2)
    }
}
