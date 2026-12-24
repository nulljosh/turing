// The iPhone recording on the landing page: a person's pace, one key at a time, with the mock Samantha. simctl records the
// screen while this runs (.github/workflows/apps.yml). TEST_RUNNER_FILM_MARKS names a file that gets the moment the app is up.
import XCTest

final class Film: XCTestCase {
    func testFilm() throws {
        let app = XCUIApplication()
        app.launchArguments = ["--mock"]
        app.launch()
        XCTAssertTrue(app.buttons["Time in Tokyo"].waitForExistence(timeout: 40))
        if let marks = ProcessInfo.processInfo.environment["FILM_MARKS"] { try? "\(Date().timeIntervalSince1970)".write(toFile: marks, atomically: true, encoding: .utf8) }
        usleep(1_800_000)
        app.buttons["Time in Tokyo"].tap()
        sleep(3)
        let field = app.textViews.firstMatch.exists ? app.textViews.firstMatch : app.textFields.firstMatch
        func ask(_ text: String, wait: UInt32) {
            if !app.keyboards.firstMatch.exists { field.tap() }
            for key in text { field.typeText(String(key)) }
            app.buttons["Send"].tap()
            sleep(wait)
        }
        ask("what's 15% of 240", wait: 2)
        ask("write a python function that reverses a string", wait: 4)
        ask("delete old.zip", wait: 3)
        XCTAssertTrue(app.buttons["Yes, do it"].exists, "she asks before she deletes")
        app.buttons["Yes, do it"].tap()
        sleep(3)
    }
}
