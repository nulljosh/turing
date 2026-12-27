// Apple's own model, already on a Mac with Apple Intelligence (macOS 26 and later): nothing to download and nothing leaves the
// Mac. app/tools_llm.py asks it last, when no model of hers, oMLX or Ollama is there to answer.
// Usage: mind --check                     "yes" when the model is ready, else "no"
//        mind < {"system": "...", "prompt": "..."}   the answer. Exit 2: there is no model here. Exit 3: it would not answer.
import Foundation
#if canImport(FoundationModels)
import FoundationModels
#endif

func end(_ code: Int32, _ why: String) -> Never { FileHandle.standardError.write(Data((why + "\n").utf8)); exit(code) }
let checking = CommandLine.arguments.contains("--check")

#if canImport(FoundationModels)
if #available(macOS 26.0, *) {
    if case .available = SystemLanguageModel.default.availability {
        if checking { print("yes"); exit(0) }
        guard let ask = try? JSONDecoder().decode([String: String].self, from: FileHandle.standardInput.readDataToEndOfFile()), let prompt = ask["prompt"] else { end(3, "not a question") }
        do {
            let session = LanguageModelSession(instructions: ask["system"] ?? "")
            print(try await session.respond(to: prompt, options: GenerationOptions(temperature: 0)).content)
            exit(0)
        } catch { end(3, "\(error)") }  // its own safety rules, a language it does not know, or too long a question
    }
}
#endif
if checking { print("no"); exit(0) }
end(2, "no model here")
