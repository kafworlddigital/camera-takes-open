import AppKit

// Keep Terminal visible so the user can see startup errors and stop the helper.
guard let command = Bundle.main.url(forResource:"Camera Takes", withExtension:"command"),
      FileManager.default.isExecutableFile(atPath:command.path) else { exit(1) }
let process = Process()
if CommandLine.arguments.dropFirst() == ["--test"] {
    guard let script = Bundle.main.url(forResource:"takes",withExtension:"py") else { exit(1) }
    process.executableURL=URL(fileURLWithPath:"/usr/bin/python3")
    process.arguments=["-I","-B",script.path,"--test"]
} else {
    process.executableURL=URL(fileURLWithPath:"/usr/bin/open")
    process.arguments=["-a","Terminal",command.path]
}
try process.run()
process.waitUntilExit()
exit(process.terminationStatus)
