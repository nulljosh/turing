// Voice: dictation in (Apple's speech recognizer, on the phone when it can) and her reply read out loud.
// A turn asked by voice is answered by voice; a typed turn stays quiet.
import AVFoundation
import Speech

@Observable
final class Voice: NSObject, AVSpeechSynthesizerDelegate {
    static let shared = Voice()
    var level: Float = 0               // how loud you are right now, 0 to 1
    var reading: UUID?                 // the reply being read out loud
    var listening = false
    var heard = ""                     // the live transcript while the mic is open
    var problem: String? = nil {      // shown on the voice screen for a few seconds, then gone
        didSet { if let p = problem { DispatchQueue.main.asyncAfter(deadline: .now() + 4) { if self.problem == p { self.problem = nil } } } }
    }

    private let engine = AVAudioEngine()
    private let recognizer = SFSpeechRecognizer()
    private var request: SFSpeechAudioBufferRecognitionRequest?
    private var task: SFSpeechRecognitionTask?
    private let speaker = AVSpeechSynthesizer()

    override private init() { super.init(); speaker.delegate = self }
    func speechSynthesizer(_ s: AVSpeechSynthesizer, didFinish u: AVSpeechUtterance) { DispatchQueue.main.async { self.reading = nil } }

    /// Stops reading.
    func hush() { speaker.stopSpeaking(at: .immediate); reading = nil }

    /// Opens the mic after asking once for speech and microphone access.
    func start() {
        problem = nil
        SFSpeechRecognizer.requestAuthorization { status in
            AVAudioApplication.requestRecordPermission { mic in
                DispatchQueue.main.async {
                    guard status == .authorized, mic else { self.problem = "Turn on Microphone and Speech Recognition for Samantha in Settings."; return }
                    do { try self.open() } catch { self.problem = "The microphone did not start." ; self.stop() }
                }
            }
        }
    }

    private func open() throws {
        guard let recognizer, recognizer.isAvailable else { problem = "Dictation is not available right now."; return }
        hush()
        #if os(iOS)
        let session = AVAudioSession.sharedInstance()
        try session.setCategory(.playAndRecord, mode: .measurement, options: [.duckOthers, .defaultToSpeaker])
        try session.setActive(true, options: .notifyOthersOnDeactivation)
        #endif
        let req = SFSpeechAudioBufferRecognitionRequest()
        req.shouldReportPartialResults = true
        if recognizer.supportsOnDeviceRecognition { req.requiresOnDeviceRecognition = true }
        request = req
        heard = ""
        let input = engine.inputNode
        let format = input.outputFormat(forBus: 0)
        // No microphone (a Mac mini, a simulator): installing a tap on a zero-channel input crashes, so say so instead.
        guard format.channelCount > 0, format.sampleRate > 0 else { problem = "No microphone found. Plug one in and try again."; return }
        input.removeTap(onBus: 0)
        input.installTap(onBus: 0, bufferSize: 1024, format: format) { [weak self] buf, _ in
            req.append(buf)
            guard let samples = buf.floatChannelData?[0], buf.frameLength > 0 else { return }
            let sum = (0..<Int(buf.frameLength)).reduce(Float(0)) { $0 + samples[$1] * samples[$1] }
            let loud = min(1, sqrt(sum / Float(buf.frameLength)) * 9)
            DispatchQueue.main.async { self?.level = loud }
        }
        engine.prepare()
        try engine.start()
        listening = true
        task = recognizer.recognitionTask(with: req) { result, error in
            DispatchQueue.main.async {
                if let result { self.heard = result.bestTranscription.formattedString }
                if error != nil || result?.isFinal == true { self.stop() }
            }
        }
    }

    /// Closes the mic and returns what was heard.
    @discardableResult
    func stop() -> String {
        if engine.isRunning { engine.stop(); engine.inputNode.removeTap(onBus: 0) }
        request?.endAudio()
        task?.cancel()
        request = nil; task = nil
        listening = false; level = 0
        #if os(iOS)
        try? AVAudioSession.sharedInstance().setCategory(.playback, mode: .spokenAudio)
        #endif
        return heard
    }

    /// Reads a reply out loud, without code blocks or Markdown marks.
    func say(_ text: String, id: UUID? = nil) {
        hush()
        let plain = text.replacingOccurrences(of: "```[\\s\\S]*?```", with: " There is code on screen. ", options: .regularExpression)
            .replacingOccurrences(of: "[*_`#>]", with: "", options: .regularExpression)
        guard !plain.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return }
        #if os(iOS)
        try? AVAudioSession.sharedInstance().setCategory(.playback, mode: .spokenAudio)
        try? AVAudioSession.sharedInstance().setActive(true)
        #endif
        let u = AVSpeechUtterance(string: plain)
        u.voice = AVSpeechSynthesisVoice(language: Locale.current.identifier.replacingOccurrences(of: "_", with: "-"))
        reading = id
        speaker.speak(u)
    }
}
