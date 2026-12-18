"""Written before payroll/calculator.py (TDD): the money rules of a run."""

from payroll.calculator import Payslip, compute_payslip, invoice_lines_for


def test_payslip_flat_tax_rounds_half_up_in_minor_units():
    slip = compute_payslip(salary_minor=500_001, tax_rate_bp=3000, employer_rate_bp=2000)
    assert slip == Payslip(gross_minor=500_001, tax_minor=150_000, net_minor=350_001, employer_minor=100_000)
    assert slip.gross_minor == slip.tax_minor + slip.net_minor


def test_invoice_lines_per_cost_centre_sum_to_employer_cost():
    slips = [
        ("Engineering", compute_payslip(600_000, 3000, 2000)),
        ("Engineering", compute_payslip(400_000, 2400, 3000)),
        ("Sales", compute_payslip(300_000, 2500, 1100)),
    ]
    by_cc = invoice_lines_for(slips, currency="EUR")
    assert set(by_cc) == {"Engineering", "Sales"}
    eng = by_cc["Engineering"]
    assert [line.amount_minor for line in eng] == [1_000_000, 240_000, 19_000, 39_800]
    assert "2 employees" in eng[0].text
