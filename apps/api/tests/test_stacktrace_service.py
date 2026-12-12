from app.services.stacktrace_service import parse_stack_trace


def test_parses_common_nodejs_unix_and_windows_frames() -> None:
    trace = """TypeError: Cannot read properties of undefined (reading 'amount')
    at processPayment (/app/src/payment.js:42:15)
    at async handleRequest (C:\\repo\\src\\server.ts:18:9)
    at Object.<anonymous> (file:///app/src/index.mjs:5:1)
    at /app/src/bare.js:10:4
    at process.processTicksAndRejections (node:internal/process/task_queues:95:5)
    at Layer.handle (/app/node_modules/express/lib/router/layer.js:95:5)
    at Array.forEach (<anonymous>)
"""
    parsed = parse_stack_trace(trace)

    assert "Cannot read properties of undefined" in parsed.error_message
    assert len(parsed.frames) == 7

    f0 = parsed.frames[0]
    assert f0.function_name == "processPayment"
    assert f0.normalized_path == "app/src/payment.js"
    assert f0.line == 42
    assert f0.column == 15
    assert not f0.is_internal
    assert not f0.is_dependency

    f1 = parsed.frames[1]
    assert f1.function_name == "async handleRequest"
    assert f1.normalized_path == "repo/src/server.ts"
    assert f1.line == 18

    f2 = parsed.frames[2]
    assert f2.normalized_path == "app/src/index.mjs"
    assert f2.line == 5

    f3 = parsed.frames[3]
    assert f3.function_name is None
    assert f3.normalized_path == "app/src/bare.js"
    assert f3.line == 10

    assert parsed.frames[4].is_internal is True
    assert parsed.frames[5].is_dependency is True
    assert parsed.frames[6].is_internal is True


def test_handles_missing_line_numbers_and_malformed_traces() -> None:
    missing_line_trace = "Error: Boom\n    at myFunc (src/payment.js)\n"
    parsed = parse_stack_trace(missing_line_trace)
    assert len(parsed.frames) == 1
    assert parsed.frames[0].function_name == "myFunc"
    assert parsed.frames[0].normalized_path == "src/payment.js"
    assert parsed.frames[0].line is None

    malformed = parse_stack_trace("just some plain text without stack frames")
    assert malformed.error_message == "just some plain text without stack frames"
    assert malformed.frames == []

    empty = parse_stack_trace("   \n ")
    assert empty.error_message == ""
    assert empty.frames == []
