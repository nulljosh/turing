// Siri, Shortcuts and Spotlight: "Ask Samantha". Her exact tools answer without opening the app; anything that needs her
// models says so, because Siri gives an answer too little memory to load them.
import AppIntents

struct AskSamantha: AppIntent {
    static var title: LocalizedStringResource = "Ask Samantha"
    static var description = IntentDescription("The time anywhere, sums, units, days until a date, dice, and what she remembers. Answered with no network.")  // Apple refuses its own product names here (90626)

    @Parameter(title: "Question", requestValueDialog: "What would you like to ask?")
    var question: String

    static var parameterSummary: some ParameterSummary { Summary("Ask Samantha \(\.$question)") }

    func perform() async throws -> some IntentResult & ReturnsValue<String> & ProvidesDialog {
        let answer = Twins.shared.answer(question) ?? "That one needs my models. Open the app and ask me there."
        return .result(value: answer, dialog: IntentDialog(stringLiteral: answer))
    }
}

struct SamanthaShortcuts: AppShortcutsProvider {
    static var appShortcuts: [AppShortcut] {
        AppShortcut(intent: AskSamantha(), phrases: ["Ask \(.applicationName)", "Ask \(.applicationName) a question"], shortTitle: "Ask Samantha", systemImageName: "t.square.fill")
    }
}
