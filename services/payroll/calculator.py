"""Pure payroll maths. Money is integer minor units; one flat tax and employer rate per country."""

from collections import defaultdict
from dataclasses import dataclass

HEALTH_TOP_UP_MINOR = 9_500  # per employee per month
SERVICE_FEE_MINOR = 19_900  # per employee per month


@dataclass(frozen=True)
class Payslip:
    gross_minor: int
    tax_minor: int
    net_minor: int
    employer_minor: int


@dataclass(frozen=True)
class Line:
    text: str
    amount_minor: int


def _bp(amount_minor: int, rate_bp: int) -> int:
    """amount * rate / 10_000, rounded half up, in integers only."""
    return (amount_minor * rate_bp + 5_000) // 10_000


def compute_payslip(salary_minor: int, tax_rate_bp: int, employer_rate_bp: int) -> Payslip:
    tax = _bp(salary_minor, tax_rate_bp)
    return Payslip(salary_minor, tax, salary_minor - tax, _bp(salary_minor, employer_rate_bp))


def invoice_lines_for(slips: list[tuple[str, Payslip]], currency: str) -> dict[str, list[Line]]:
    """Four lines per cost centre: salaries, employer contributions, health top-up, service fee."""
    groups: dict[str, list[Payslip]] = defaultdict(list)
    for cost_centre, slip in slips:
        groups[cost_centre].append(slip)
    out: dict[str, list[Line]] = {}
    for cc, group in sorted(groups.items()):
        n = len(group)
        out[cc] = [
            Line(f"Gross salaries, {cc} team ({n} employees)", sum(s.gross_minor for s in group)),
            Line(f"Employer social security contributions, {cc}", sum(s.employer_minor for s in group)),
            Line(f"Private health insurance top-up, {n} members", n * HEALTH_TOP_UP_MINOR),
            Line(
                f"Employer of record service fee, {n} x {currency} {SERVICE_FEE_MINOR / 100:.2f}", n * SERVICE_FEE_MINOR
            ),
        ]
    return out
