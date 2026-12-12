from app.services.parser_service import parse_source_code


def test_parses_javascript_symbols_and_imports() -> None:
    code = """
import { validate } from './validator.js';
const helper = require('./helper');

export function processPayment(order) {
  return validate(order);
}

const formatAmount = (amount) => amount.toFixed(2);

class PaymentService {
  charge(card) {
    return card.id;
  }
}
"""
    result = parse_source_code("src/payment.js", code)

    assert not result.has_syntax_error
    names_types = [(s.name, s.symbol_type) for s in result.symbols]
    assert ("processPayment", "function") in names_types
    assert ("formatAmount", "arrow_function") in names_types
    assert ("PaymentService", "class") in names_types
    assert ("PaymentService.charge", "method") in names_types

    specs = [(i.specifier, i.kind) for i in result.imports]
    assert ("./validator.js", "import") in specs
    assert ("./helper", "require") in specs

    fn_sym = next(s for s in result.symbols if s.name == "processPayment")
    assert fn_sym.start_line == 5
    assert fn_sym.end_line == 7


def test_parses_typescript_and_tsx_files() -> None:
    ts_code = """
import type { Order } from './types';
export { buildReceipt } from './receipt';

export function calculateTotal(items: number[]): number {
  return items.reduce((acc, n) => acc + n, 0);
}
"""
    ts_res = parse_source_code("src/calc.ts", ts_code)
    assert not ts_res.has_syntax_error
    assert any(s.name == "calculateTotal" and s.symbol_type == "function" for s in ts_res.symbols)
    assert ("./types", "import") in [(i.specifier, i.kind) for i in ts_res.imports]
    assert ("./receipt", "reexport") in [(i.specifier, i.kind) for i in ts_res.imports]

    tsx_code = """
export function StatusBadge({ label }: { label: string }) {
  return <span>{label}</span>;
}
"""
    tsx_res = parse_source_code("src/StatusBadge.tsx", tsx_code)
    assert not tsx_res.has_syntax_error
    assert any(s.name == "StatusBadge" and s.symbol_type == "function" for s in tsx_res.symbols)


def test_handles_empty_and_invalid_syntax_gracefully() -> None:
    empty_res = parse_source_code("src/empty.js", "   \n\n ")
    assert empty_res.symbols == []
    assert empty_res.imports == []
    assert not empty_res.has_syntax_error

    broken_code = """
function validBeforeCrash() {
  return 42;
}
function broken( {
"""
    broken_res = parse_source_code("src/broken.js", broken_code)
    assert broken_res.has_syntax_error
    assert any(s.name == "validBeforeCrash" for s in broken_res.symbols)
