import SwiftUI

struct DashboardView: View {
    @EnvironmentObject var appState: AppState

    var body: some View {
        ScrollView {
            VStack(spacing: 20) {
                // Header
                HStack {
                    VStack(alignment: .leading) {
                        Text("Good \(timeOfDayGreeting)")
                            .font(.largeTitle)
                            .fontWeight(.bold)
                        Text(Date(), style: .date)
                            .font(.title3)
                            .foregroundColor(.secondary)
                    }
                    Spacer()
                    Button(action: {
                        Task { await appState.refreshDashboard() }
                    }) {
                        Image(systemName: "arrow.clockwise")
                            .font(.title2)
                    }
                    .buttonStyle(.borderless)
                }
                .padding(.horizontal)

                // Quick Actions
                HStack(spacing: 16) {
                    QuickActionCard(icon: "bubble.left.and.bubble.right",
                                    title: "Ask Jim", subtitle: "Start a conversation", color: .blue) {
                        appState.newConversation()
                    }
                    QuickActionCard(icon: "doc.text",
                                    title: "Daily Brief", subtitle: "Get your morning summary", color: .purple) {
                        Task { await appState.sendMessage("Give me my daily brief — calendar, email priorities, and key items for today.") }
                        appState.navigateToChat = true
                    }
                    QuickActionCard(icon: "calendar",
                                    title: "Prep Meeting", subtitle: "Prepare for next meeting", color: .orange) {
                        Task { await appState.sendMessage("Help me prepare for my next meeting. Review the calendar and give me talking points.") }
                        appState.navigateToChat = true
                    }
                    QuickActionCard(icon: "envelope",
                                    title: "Email Triage", subtitle: "Review priority emails", color: .green) {
                        Task { await appState.sendMessage("Triage my inbox — what needs my attention right now?") }
                        appState.navigateToChat = true
                    }
                }
                .padding(.horizontal)

                // Main dashboard grid
                HStack(alignment: .top, spacing: 20) {
                    VStack(spacing: 16) {
                        CalendarCard()
                        PendingActionsCard()
                    }
                    .frame(maxWidth: .infinity)

                    VStack(spacing: 16) {
                        EmailSummaryCard()
                        RecentConversationsCard()
                    }
                    .frame(maxWidth: .infinity)
                }
                .padding(.horizontal)
            }
            .padding(.vertical)
        }
        .task {
            await appState.refreshDashboard()
        }
    }

    var timeOfDayGreeting: String {
        let hour = Calendar.current.component(.hour, from: Date())
        switch hour {
        case 0..<12: return "Morning"
        case 12..<17: return "Afternoon"
        default: return "Evening"
        }
    }
}

struct QuickActionCard: View {
    let icon: String
    let title: String
    let subtitle: String
    let color: Color
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            VStack(spacing: 8) {
                Image(systemName: icon)
                    .font(.title)
                    .foregroundColor(color)
                Text(title)
                    .font(.headline)
                    .foregroundColor(.primary)
                Text(subtitle)
                    .font(.caption)
                    .foregroundColor(.secondary)
            }
            .frame(maxWidth: .infinity)
            .padding()
            .background(color.opacity(0.1))
            .clipShape(RoundedRectangle(cornerRadius: 12))
        }
        .buttonStyle(.plain)
    }
}

struct CalendarCard: View {
    @EnvironmentObject var appState: AppState

    var body: some View {
        DashboardCard(title: "Today's Calendar", icon: "calendar") {
            if let events = appState.dashboardData?.calendarEvents, !events.isEmpty {
                ForEach(events) { event in
                    Button(action: {
                        Task {
                            await appState.sendMessage("Help me prepare for this meeting: \(event.title) at \(event.startTime)")
                        }
                        appState.navigateToChat = true
                    }) {
                        HStack {
                            Rectangle()
                                .fill(Color.blue)
                                .frame(width: 3)
                            VStack(alignment: .leading, spacing: 2) {
                                Text(event.title)
                                    .font(.subheadline)
                                    .fontWeight(.medium)
                                Text("\(event.startTime) - \(event.endTime)")
                                    .font(.caption)
                                    .foregroundColor(.secondary)
                            }
                            Spacer()
                            Image(systemName: "chevron.right")
                                .font(.caption2)
                                .foregroundColor(.secondary.opacity(0.5))
                        }
                        .padding(.vertical, 4)
                        .contentShape(Rectangle())
                    }
                    .buttonStyle(.plain)
                }
            } else {
                Text("No events today")
                    .foregroundColor(.secondary)
                    .font(.subheadline)
            }
        }
    }
}

struct EmailSummaryCard: View {
    @EnvironmentObject var appState: AppState

    var body: some View {
        DashboardCard(title: "Email", icon: "envelope") {
            VStack(alignment: .leading, spacing: 8) {
                EmailRow(icon: "envelope.badge", label: "Unread", value: "--", color: .blue) {
                    Task {
                        await appState.sendMessage("Show me my unread emails and summarize the important ones.")
                    }
                    appState.navigateToChat = true
                }
                EmailRow(icon: "exclamationmark.circle", label: "Priority", value: "--", color: .red) {
                    Task {
                        await appState.sendMessage("What are my highest priority emails right now? Flag anything urgent.")
                    }
                    appState.navigateToChat = true
                }
                EmailRow(icon: "arrowshape.turn.up.left", label: "Needs Reply", value: "--", color: .orange) {
                    Task {
                        await appState.sendMessage("Which emails need my reply? Draft responses for the most important ones.")
                    }
                    appState.navigateToChat = true
                }
            }
        }
    }
}

struct EmailRow: View {
    let icon: String
    let label: String
    let value: String
    let color: Color
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            HStack {
                Label(label, systemImage: icon)
                Spacer()
                Text(value)
                    .fontWeight(.semibold)
                    .foregroundColor(color)
                Image(systemName: "chevron.right")
                    .font(.caption2)
                    .foregroundColor(.secondary.opacity(0.5))
            }
            .font(.subheadline)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
    }
}

struct PendingActionsCard: View {
    @EnvironmentObject var appState: AppState

    var body: some View {
        DashboardCard(title: "Pending Actions", icon: "checkmark.circle") {
            if appState.pendingActions.isEmpty {
                Text("No pending actions")
                    .foregroundColor(.secondary)
                    .font(.subheadline)
            } else {
                ForEach(appState.pendingActions) { action in
                    HStack {
                        Image(systemName: "circle")
                            .foregroundColor(.orange)
                        Text(action.description)
                            .font(.subheadline)
                        Spacer()
                        Button("Approve") {}
                            .buttonStyle(.bordered)
                            .controlSize(.small)
                    }
                }
            }
        }
    }
}

struct RecentConversationsCard: View {
    @EnvironmentObject var appState: AppState

    var body: some View {
        DashboardCard(title: "Recent Conversations", icon: "clock") {
            if appState.conversations.isEmpty {
                Text("No conversations yet")
                    .foregroundColor(.secondary)
                    .font(.subheadline)
            } else {
                ForEach(appState.conversations.prefix(5)) { conv in
                    Button(action: {
                        appState.openConversation(conv.id)
                    }) {
                        HStack {
                            Image(systemName: "bubble.left")
                                .foregroundColor(.blue)
                            Text(conv.displayTitle)
                                .font(.subheadline)
                                .lineLimit(1)
                            Spacer()
                            Text(conv.createdAt, style: .relative)
                                .font(.caption2)
                                .foregroundColor(.secondary)
                            Image(systemName: "chevron.right")
                                .font(.caption2)
                                .foregroundColor(.secondary.opacity(0.5))
                        }
                        .padding(.vertical, 2)
                        .contentShape(Rectangle())
                    }
                    .buttonStyle(.plain)
                }
            }
        }
    }
}

struct DashboardCard<Content: View>: View {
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
