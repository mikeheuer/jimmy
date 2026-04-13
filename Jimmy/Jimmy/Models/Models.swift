import Foundation

// MARK: - Chat Models

struct ChatMessage: Identifiable, Codable {
    let id: UUID
    let role: MessageRole
    let content: String
    let timestamp: Date
    var domain: String?
    var qaVerdict: String?
    var attachments: [String]?

    init(role: MessageRole, content: String, domain: String? = nil,
         qaVerdict: String? = nil, attachments: [String]? = nil) {
        self.id = UUID()
        self.role = role
        self.content = content
        self.timestamp = Date()
        self.domain = domain
        self.qaVerdict = qaVerdict
        self.attachments = attachments
    }
}

enum MessageRole: String, Codable {
    case user
    case assistant
    case system
}

struct Conversation: Identifiable {
    let id: String
    var messages: [ChatMessage] = []
    var title: String?
    let createdAt: Date = Date()

    var displayTitle: String {
        title ?? messages.first?.content.prefix(50).description ?? "New Conversation"
    }
}

// MARK: - API Response Models

struct ConversationResponse: Codable {
    let message: String
    let conversationId: String
    let domain: String
    let qaVerdict: String
    let artifacts: [[String: AnyCodable]]
    let sources: [String]

    enum CodingKeys: String, CodingKey {
        case message
        case conversationId = "conversation_id"
        case domain
        case qaVerdict = "qa_verdict"
        case artifacts
        case sources
    }
}

struct HealthResponse: Codable {
    let status: String
    let version: String
}

struct StatusResponse: Codable {
    let status: String
    let provider: String
    let model: String
    let qaModel: String
    let mcpServers: [MCPServer]
    let agentCount: Int
    let memoryEntries: Int

    enum CodingKeys: String, CodingKey {
        case status, provider, model
        case qaModel = "qa_model"
        case mcpServers = "mcp_servers"
        case agentCount = "agent_count"
        case memoryEntries = "memory_entries"
    }
}

struct MCPServer: Codable {
    let name: String
    let status: String
}

// MARK: - Dashboard Models

struct DashboardData: Codable {
    let calendarEvents: [CalendarEvent]
    let emailSummary: [String: AnyCodable]
    let recentMessages: [[String: AnyCodable]]
    let pendingActions: [ActionRequest]
    let dailyBrief: String

    enum CodingKeys: String, CodingKey {
        case calendarEvents = "calendar_events"
        case emailSummary = "email_summary"
        case recentMessages = "recent_messages"
        case pendingActions = "pending_actions"
        case dailyBrief = "daily_brief"
    }
}

struct CalendarEvent: Identifiable, Codable {
    var id: String { title + startTime }
    let title: String
    let startTime: String
    let endTime: String
    let location: String?

    enum CodingKeys: String, CodingKey {
        case title
        case startTime = "start_time"
        case endTime = "end_time"
        case location
    }
}

struct ActionRequest: Identifiable, Codable {
    var id: String { actionId }
    let actionId: String
    let actionType: String
    let description: String
    let requiresApproval: Bool

    enum CodingKeys: String, CodingKey {
        case actionId = "action_id"
        case actionType = "action_type"
        case description
        case requiresApproval = "requires_approval"
    }
}

// MARK: - AnyCodable helper

struct AnyCodable: Codable {
    let value: Any

    init(_ value: Any) {
        self.value = value
    }

    init(from decoder: Decoder) throws {
        let container = try decoder.singleValueContainer()
        if let string = try? container.decode(String.self) {
            value = string
        } else if let int = try? container.decode(Int.self) {
            value = int
        } else if let double = try? container.decode(Double.self) {
            value = double
        } else if let bool = try? container.decode(Bool.self) {
            value = bool
        } else if let array = try? container.decode([AnyCodable].self) {
            value = array.map(\.value)
        } else if let dict = try? container.decode([String: AnyCodable].self) {
            value = dict.mapValues(\.value)
        } else {
            value = NSNull()
        }
    }

    func encode(to encoder: Encoder) throws {
        var container = encoder.singleValueContainer()
        if let string = value as? String {
            try container.encode(string)
        } else if let int = value as? Int {
            try container.encode(int)
        } else if let double = value as? Double {
            try container.encode(double)
        } else if let bool = value as? Bool {
            try container.encode(bool)
        } else {
            try container.encodeNil()
        }
    }
}
