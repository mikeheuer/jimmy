import SwiftUI
import UniformTypeIdentifiers

struct ChatView: View {
    @EnvironmentObject var appState: AppState
    @State private var inputText = ""
    @State private var attachments: [FileAttachment] = []
    @State private var isDropTargeted = false
    @FocusState private var isInputFocused: Bool

    var currentMessages: [ChatMessage] {
        if let convId = appState.currentConversationId,
           let conv = appState.conversations.first(where: { $0.id == convId }) {
            return conv.messages
        }
        return []
    }

    var body: some View {
        VStack(spacing: 0) {
            // Messages area
            ScrollViewReader { proxy in
                ScrollView {
                    LazyVStack(spacing: 16) {
                        if currentMessages.isEmpty {
                            WelcomeView()
                                .padding(.top, 60)
                        }

                        ForEach(currentMessages) { message in
                            MessageBubble(message: message)
                                .id(message.id)
                        }

                        if appState.isProcessing {
                            ThinkingIndicator()
                        }
                    }
                    .padding()
                }
                .onChange(of: currentMessages.count) { _, _ in
                    if let lastId = currentMessages.last?.id {
                        withAnimation {
                            proxy.scrollTo(lastId, anchor: .bottom)
                        }
                    }
                }
            }
            .onDrop(of: [.fileURL], isTargeted: $isDropTargeted) { providers in
                handleFileDrop(providers)
            }
            .overlay {
                if isDropTargeted {
                    RoundedRectangle(cornerRadius: 12)
                        .stroke(Color.accentColor, lineWidth: 3)
                        .background(Color.accentColor.opacity(0.1))
                        .clipShape(RoundedRectangle(cornerRadius: 12))
                        .overlay {
                            VStack(spacing: 8) {
                                Image(systemName: "doc.badge.plus")
                                    .font(.largeTitle)
                                Text("Drop files to attach")
                                    .font(.headline)
                            }
                            .foregroundColor(.accentColor)
                        }
                }
            }

            Divider()

            // Attachments bar
            if !attachments.isEmpty {
                ScrollView(.horizontal, showsIndicators: false) {
                    HStack(spacing: 8) {
                        ForEach(attachments) { file in
                            HStack(spacing: 4) {
                                Image(systemName: "doc.fill")
                                    .font(.caption)
                                Text(file.name)
                                    .font(.caption)
                                    .lineLimit(1)
                                Button(action: {
                                    attachments.removeAll { $0.id == file.id }
                                }) {
                                    Image(systemName: "xmark.circle.fill")
                                        .font(.caption)
                                }
                                .buttonStyle(.borderless)
                            }
                            .padding(.horizontal, 8)
                            .padding(.vertical, 4)
                            .background(Color.accentColor.opacity(0.15))
                            .clipShape(Capsule())
                        }
                    }
                    .padding(.horizontal)
                    .padding(.top, 8)
                }
            }

            // Input area
            HStack(spacing: 12) {
                Button(action: openFilePicker) {
                    Image(systemName: "paperclip")
                        .font(.title3)
                        .foregroundColor(.secondary)
                }
                .buttonStyle(.borderless)

                TextField("Ask Jim anything...", text: $inputText, axis: .vertical)
                    .textFieldStyle(.plain)
                    .lineLimit(1...5)
                    .focused($isInputFocused)
                    .onSubmit {
                        sendMessage()
                    }
                    .padding(12)
                    .background(Color(.textBackgroundColor))
                    .clipShape(RoundedRectangle(cornerRadius: 12))

                Button(action: sendMessage) {
                    Image(systemName: "arrow.up.circle.fill")
                        .font(.title)
                        .foregroundColor(inputText.isEmpty ? .gray : .accentColor)
                }
                .buttonStyle(.borderless)
                .disabled(inputText.isEmpty || appState.isProcessing)
                .keyboardShortcut(.return, modifiers: .command)
            }
            .padding()
        }
        .onAppear {
            isInputFocused = true
        }
    }

    func sendMessage() {
        let text = inputText.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty else { return }
        let currentAttachments = attachments
        inputText = ""
        attachments = []
        Task { await appState.sendMessage(text, attachments: currentAttachments) }
    }

    func openFilePicker() {
        let panel = NSOpenPanel()
        panel.allowsMultipleSelection = true
        panel.canChooseDirectories = false
        panel.allowedContentTypes = [.text, .pdf, .plainText, .json, .yaml,
                                      .html, .xml, .sourceCode, .data]
        if panel.runModal() == .OK {
            for url in panel.urls {
                if let attachment = loadFile(url: url) {
                    attachments.append(attachment)
                }
            }
        }
    }

    func handleFileDrop(_ providers: [NSItemProvider]) -> Bool {
        for provider in providers {
            provider.loadItem(forTypeIdentifier: UTType.fileURL.identifier, options: nil) { data, _ in
                guard let data = data as? Data,
                      let url = URL(dataRepresentation: data, relativeTo: nil) else { return }
                if let attachment = loadFile(url: url) {
                    DispatchQueue.main.async {
                        attachments.append(attachment)
                    }
                }
            }
        }
        return true
    }

    func loadFile(url: URL) -> FileAttachment? {
        let maxSize = 256 * 1024 // 256KB
        guard let attrs = try? FileManager.default.attributesOfItem(atPath: url.path),
              let size = attrs[.size] as? Int, size <= maxSize else {
            return nil
        }
        guard let content = try? String(contentsOf: url, encoding: .utf8) else {
            return nil
        }
        return FileAttachment(name: url.lastPathComponent, content: content, url: url)
    }
}

struct WelcomeView: View {
    @EnvironmentObject var appState: AppState

    var body: some View {
        VStack(spacing: 16) {
            Image(systemName: "brain.head.profile")
                .font(.system(size: 60))
                .foregroundColor(.accentColor)

            Text("Hi, I'm Jim")
                .font(.largeTitle)
                .fontWeight(.bold)

            Text("Your Chief of Staff")
                .font(.title2)
                .foregroundColor(.secondary)

            VStack(alignment: .leading, spacing: 12) {
                SuggestionRow(icon: "doc.text", text: "Prepare a brief for tomorrow's board meeting") {
                    Task { await appState.sendMessage("Prepare a brief for tomorrow's board meeting.") }
                }
                SuggestionRow(icon: "chart.bar", text: "Analyze our Q1 IT budget variance") {
                    Task { await appState.sendMessage("Analyze our Q1 IT budget variance.") }
                }
                SuggestionRow(icon: "person.2", text: "Draft talking points for 1:1 with the CFO") {
                    Task { await appState.sendMessage("Draft talking points for my 1:1 with the CFO.") }
                }
                SuggestionRow(icon: "shield.checkered", text: "Review the new vendor security assessment") {
                    Task { await appState.sendMessage("Review the new vendor security assessment.") }
                }
            }
            .padding(.top, 20)

            Text("Drop files into this chat to reference them")
                .font(.caption)
                .foregroundColor(.secondary)
                .padding(.top, 8)
        }
    }
}

struct SuggestionRow: View {
    let icon: String
    let text: String
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            HStack(spacing: 12) {
                Image(systemName: icon)
                    .frame(width: 24)
                    .foregroundColor(.accentColor)
                Text(text)
                    .font(.subheadline)
                    .foregroundColor(.primary)
            }
            .padding(.horizontal, 16)
            .padding(.vertical, 10)
            .background(Color.accentColor.opacity(0.05))
            .clipShape(RoundedRectangle(cornerRadius: 8))
        }
        .buttonStyle(.plain)
    }
}

struct MessageBubble: View {
    let message: ChatMessage

    var isUser: Bool { message.role == .user }

    var body: some View {
        HStack(alignment: .top, spacing: 12) {
            if isUser { Spacer(minLength: 60) }

            if !isUser {
                Image(systemName: "brain.head.profile")
                    .font(.title2)
                    .foregroundColor(.accentColor)
                    .frame(width: 32, height: 32)
            }

            VStack(alignment: isUser ? .trailing : .leading, spacing: 4) {
                if !isUser, let domain = message.domain {
                    HStack(spacing: 4) {
                        Text(domainLabel(domain))
                            .font(.caption2)
                            .padding(.horizontal, 6)
                            .padding(.vertical, 2)
                            .background(domainColor(domain).opacity(0.2))
                            .clipShape(Capsule())

                        if let verdict = message.qaVerdict {
                            Text(verdictIcon(verdict))
                                .font(.caption2)
                        }
                    }
                }

                // Show attachments if present
                if let files = message.attachments, !files.isEmpty {
                    HStack(spacing: 4) {
                        ForEach(files, id: \.self) { name in
                            Label(name, systemImage: "doc.fill")
                                .font(.caption2)
                                .padding(.horizontal, 6)
                                .padding(.vertical, 2)
                                .background(Color.secondary.opacity(0.15))
                                .clipShape(Capsule())
                        }
                    }
                }

                Text(message.content)
                    .textSelection(.enabled)
                    .padding(12)
                    .background(isUser ? Color.accentColor : Color(.controlBackgroundColor))
                    .foregroundColor(isUser ? .white : .primary)
                    .clipShape(RoundedRectangle(cornerRadius: 16))

                Text(message.timestamp, style: .time)
                    .font(.caption2)
                    .foregroundColor(.secondary)
            }

            if isUser {
                Image(systemName: "person.circle.fill")
                    .font(.title2)
                    .foregroundColor(.secondary)
                    .frame(width: 32, height: 32)
            }

            if !isUser { Spacer(minLength: 60) }
        }
    }

    func domainLabel(_ domain: String) -> String {
        switch domain {
        case "legal": return "Legal"
        case "finance": return "Finance"
        case "it": return "IT"
        case "branding": return "Branding"
        case "personal_relations": return "Relations"
        case "logic": return "Analysis"
        default: return "General"
        }
    }

    func domainColor(_ domain: String) -> Color {
        switch domain {
        case "legal": return .red
        case "finance": return .green
        case "it": return .blue
        case "branding": return .purple
        case "personal_relations": return .orange
        case "logic": return .teal
        default: return .gray
        }
    }

    func verdictIcon(_ verdict: String) -> String {
        switch verdict {
        case "approved": return "QA Passed"
        case "revised": return "QA Revised"
        case "escalated": return "Review Needed"
        default: return ""
        }
    }
}

struct ThinkingIndicator: View {
    @State private var dotCount = 0
    let timer = Timer.publish(every: 0.5, on: .main, in: .common).autoconnect()

    var body: some View {
        HStack(spacing: 12) {
            Image(systemName: "brain.head.profile")
                .font(.title2)
                .foregroundColor(.accentColor)
                .frame(width: 32, height: 32)

            HStack(spacing: 4) {
                ForEach(0..<3) { i in
                    Circle()
                        .fill(Color.accentColor)
                        .frame(width: 8, height: 8)
                        .opacity(dotCount % 3 == i ? 1.0 : 0.3)
                }
            }
            .padding(12)
            .background(Color(.controlBackgroundColor))
            .clipShape(RoundedRectangle(cornerRadius: 16))

            Spacer()
        }
        .onReceive(timer) { _ in
            dotCount += 1
        }
    }
}

struct ConversationListView: View {
    @EnvironmentObject var appState: AppState

    var body: some View {
        List {
            if appState.conversations.isEmpty {
                ContentUnavailableView(
                    "No Conversations Yet",
                    systemImage: "bubble.left.and.bubble.right",
                    description: Text("Start a conversation with Jim from the Chat tab")
                )
            } else {
                ForEach(appState.conversations) { conv in
                    Button(action: {
                        appState.openConversation(conv.id)
                    }) {
                        VStack(alignment: .leading, spacing: 4) {
                            Text(conv.displayTitle)
                                .font(.headline)
                                .lineLimit(1)
                            HStack {
                                Text("\(conv.messages.count) messages")
                                    .font(.caption)
                                Spacer()
                                Text(conv.createdAt, style: .relative)
                                    .font(.caption)
                            }
                            .foregroundColor(.secondary)
                        }
                        .padding(.vertical, 4)
                        .contentShape(Rectangle())
                    }
                    .buttonStyle(.plain)
                }
            }
        }
    }
}
