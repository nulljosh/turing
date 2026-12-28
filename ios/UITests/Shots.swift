// Throwaway: walks the app with the mock Samantha and saves a screenshot of every screen for grading.
// Run: xcodebuild test -scheme Samantha -destination 'id=<sim udid>' -only-testing:SamanthaUITests/Shots
// TEST_RUNNER_SHOTS_DIR names the folder, TEST_RUNNER_SHOTS_PREFIX the file prefix (light, dark).
import XCTest

final class Shots: XCTestCase {
    private var dir: URL { URL(fileURLWithPath: ProcessInfo.processInfo.environment["SHOTS_DIR"] ?? "/tmp") }
    private var prefix: String { ProcessInfo.processInfo.environment["SHOTS_PREFIX"] ?? "shot" }

    private func shot(_ name: String) {
        let png = XCUIScreen.main.screenshot().pngRepresentation
        try? png.write(to: dir.appendingPathComponent("\(prefix)-\(name).png"))
    }

    func testEveryScreen() throws {
        let app = XCUIApplication()
        app.launchArguments = ["--mock"]
        // A fresh simulator sometimes times out on its first launch: only that gets a second try, and the second one counts.
        let slowStart = XCTExpectedFailure.Options()
        slowStart.isStrict = false
        slowStart.issueMatcher = { $0.compactDescription.contains("Timed out while requesting launch progress") }
        XCTExpectFailure("a fresh simulator can be slow to launch the app", options: slowStart) { app.launch() }
        if app.state != .runningForeground { app.launch() }
        sleep(3)
        shot("home")

        // Voice: an empty composer shows the mic; tapping it asks for access, then listens.
        XCTAssertTrue(app.buttons["Talk"].exists, "mic button missing on an empty composer")
        app.buttons["Talk"].tap()
        let springboard = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        for _ in 0..<2 {
            sleep(2)
            for label in ["Allow", "OK"] where springboard.buttons[label].exists { springboard.buttons[label].tap() }
        }
        sleep(2)
        shot("talk")
        XCTAssertTrue(app.buttons["Close voice"].exists, "the mic opens the voice screen")
        app.buttons["Close voice"].tap()
        sleep(1)

        let field = app.textViews.firstMatch.exists ? app.textViews.firstMatch : app.textFields.firstMatch
        field.tap()
        field.typeText("what time is it in tokyo")
        shot("typing")
        XCTAssertTrue(app.buttons["Send"].exists, "send button should replace the mic once there is text")
        app.buttons["Send"].tap()
        sleep(1)
        shot("working")
        sleep(2)
        shot("chat")

        // A run of her exact tools (answered on the phone) and one plain question (the stand-in Mac answers it).
        for (i, q) in ["flip 3 coins", "what's 15% of 240", "how many days until christmas", "convert 5 miles to km",
                       "what should i pack for tofino", "write a python function that reverses a string"].enumerated() {
            field.tap()
            field.typeText(q)
            app.buttons["Send"].tap()
            sleep(2)
            shot("q\(i + 1)")
        }

        // Three sent without waiting: each is answered, in order, and one taken back is not.
        for q in ["tell me about otters", "what is 6*7", "what is 11*11", "what is 1000*1000"] { field.tap(); field.typeText(q); app.buttons["Send"].tap() }
        shot("waiting")
        let back = app.buttons["Take back: what is 1000*1000"]
        if back.exists { back.tap() }
        XCTAssertTrue(app.staticTexts.matching(NSPredicate(format: "label CONTAINS %@", "= 121")).firstMatch.waitForExistence(timeout: 15), "what was sent while she was busy is answered")
        XCTAssertTrue(app.staticTexts.matching(NSPredicate(format: "label CONTAINS %@", "= 42")).firstMatch.exists, "the first one that waited is answered too")
        sleep(1)
        shot("waited")

        app.buttons["Chats"].tap()
        sleep(1)
        shot("drawer")
        app.buttons["Close"].tap()
        sleep(1)

        field.tap()
        field.typeText("delete old.zip")
        app.buttons["Send"].tap()
        sleep(2)
        shot("confirm")
        if app.buttons["No"].exists { app.buttons["No"].tap() }
        sleep(1)

        app.buttons["New chat"].tap()
        sleep(1)
        XCTAssertTrue(app.buttons["Download"].exists, "a fresh chat offers her download until the models are here")
        app.buttons["Time in Tokyo"].tap()
        sleep(2)
        XCTAssertTrue(app.staticTexts.matching(NSPredicate(format: "label BEGINSWITH[c] %@", "time_in(tokyo")).firstMatch.exists, "a starter runs and says which tool answered")
        for label in ["Copy", "Read aloud", "Ask again"] { XCTAssertTrue(app.buttons[label].exists, "\(label) missing under her reply") }

        app.buttons["Chats"].tap()
        sleep(1)
        app.buttons.matching(NSPredicate(format: "label BEGINSWITH %@", "Settings")).firstMatch.tap()
        sleep(1)
        shot("settings")

        // A scanned code, while Settings is open: a question first, and No changes nothing.
        app.open(URL(string: "samantha://pair?host=192.168.1.20&port=8128&token=abc")!)
        let pair = app.alerts["Pair with this Mac?"]
        XCTAssertTrue(pair.waitForExistence(timeout: 8), "a pairing link asks before it pairs")
        shot("pair")
        pair.buttons["Cancel"].tap()
        sleep(1)
        app.buttons["Chats"].tap()
        XCTAssertFalse(app.staticTexts["Paired with 192.168.1.20"].waitForExistence(timeout: 2), "Cancel must not pair")
    }
}
