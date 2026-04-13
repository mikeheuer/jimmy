import Foundation
import Combine

@MainActor
class AppState: ObservableObject {
    @Published var isConnected = false
    @Published var isProcessing = false
    @Published var currentConversationId: String?
    @Published var conversations: [Conversation] = []
    @Published var dashboardData: DashboardData?
    @Published var pendingActions: [ActionRequest] = []
    @Published var statusMessage: String = "Connecting to Jim..."

    // System directive — editable from settings, injected into every conversation
    @Published var systemDirective: String {
        didSet { UserDefaults.standard.set(systemDirective, forKey: "jim_system_directive") }
    }

    // Workspaces
    @Published var workspaces: [WorkspaceInfo] = []

    // MCP Servers
    @Published var mcpServers: [MCPServerInfo] = []

    // Navigation
    @Published var navigateToChat = false

    let apiClient = JimAPIClient()

    init() {
        self.systemDirective = UserDefaults.standard.string(forKey: "jim_system_directive")
            ?? "You are Jimmy, a world-class Chief of Staff AI for a CIO executive. Be thorough, executive-level, and actionable in all responses."
        Task { await checkConnection() }
    }

    func checkConnection() async {
        do {
            let health = try await apiClient.healthCheck()
            isConnected = health
            statusMessage = health ? "Connected" : "Jim backend not reachable"
            if health {
                await refreshStatus()
            }
        } catch {
            isConnected = false
            statusMessage = "Cannot reach Jim backend — is it running?"
        }
    }

    func refreshStatus() async {
        do {
            let status = try await apiClient.getStatus()
            mcpServers = status.mcpServers.map { MCPServerInfo(name: $0.name, status: $0.status) }
        } catch {}
    }

    func sendMessage(_ text: String, attachments: [FileAttachment] = []) async {
        guard isConnected else { return }
        isProcessing = true
        statusMessage = "Jim is thinking..."

        // Build message with file context
        var fullMessage = text
        for attachment in attachments {
            fullMessage += "\n\n--- Attached file: \(attachment.name) ---\n\(attachment.content)"
        }

        // Include system directive in context
        var context: [String: Any] = [:]
        if !systemDirective.isEmpty {
            context["system_directive"] = systemDirective
        }

        do {
            let response = try await apiClient.chat(
                message: fullMessage,
                conversationId: currentConversationId
            )

            currentConversationId = response.conversationId

            if let idx = conversations.firstIndex(where: { $0.id == response.conversationId }) {
                conversations[idx].messages.append(
                    ChatMessage(role: .user, content: text, attachments: attachments.map(\.name))
                )
                conversations[idx].messages.append(
                    ChatMessage(role: .assistant, content: response.message,
                               domain: response.domain, qaVerdict: response.qaVerdict)
                )
            } else {
                var conv = Conversation(id: response.conversationId)
                conv.messages.append(ChatMessage(role: .user, content: text, attachments: attachments.map(\.name)))
                conv.messages.append(
                    ChatMessage(role: .assistant, content: response.message,
                               domain: response.domain, qaVerdict: response.qaVerdict)
                )
                conversations.insert(conv, at: 0)
            }

            statusMessage = "Ready"
        } catch {
            statusMessage = "Error: \(error.localizedDescription)"
        }

        isProcessing = false
    }

    func refreshDashboard() async {
        guard isConnected else { return }
        do {
            dashboardData = try await apiClient.getDashboard()
        } catch {
            statusMessage = "Dashboard refresh failed"
        }
    }

    func openConversation(_ conversationId: String) {
        currentConversationId = conversationId
        navigateToChat = true
    }

    func newConversation() {
        currentConversationId = nil
        navigateToChat = true
    }

    // MARK: - Workspace Management

    func refreshWorkspaces() async {
        do {
            workspaces = try await apiClient.getWorkspaces()
        } catch {}
    }

    func addWorkspace(path: String, alias: String?) async {
        do {
            _ = try await apiClient.addWorkspace(path: path, alias: alias)
            await refreshWorkspaces()
        } catch {}
    }

    func removeWorkspace(alias: String) async {
        do {
            try await apiClient.removeWorkspace(alias: alias)
            await refreshWorkspaces()
        } catch {}
    }
}

struct FileAttachment: Identifiable {
    let id = UUID()
    let name: String
    let content: String
    let url: URL
}

struct WorkspaceInfo: Codable, Identifiable {
    var id: String { alias }
    let path: String
    let alias: String
    let hasInstructions: Bool
    let fileCount: Int

    enum CodingKeys: String, CodingKey {
        case path, alias
        case hasInstructions = "has_instructions"
        case fileCount = "file_count"
    }
}

struct MCPServerInfo: Identifiable {
    var id: String { name }
    let name: String
    let status: String
}
