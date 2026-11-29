"""Authored teaching fixtures. Expectations come from explicit requirements.

Each fixture has a boundary mutant and an ordinary output mutant. This is a
purposive sample, not an unbiased population estimate of real-world bugs.
"""
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class FaultVariant:
    id: str
    kind: str
    old: str
    new: str
    witness: object
    expected: object
    rationale: str


@dataclass(frozen=True)
class Fixture:
    id: str
    name: str
    requirement: str
    code: str
    baseline: tuple
    boundary: tuple
    faults: tuple

    def cases(self, suite):
        if suite not in ("baseline", "enhanced"):
            raise ValueError("Unknown suite")
        return self.baseline + (self.boundary if suite == "enhanced" else ())

    def to_dict(self):
        return asdict(self)


def numeric(fid, name, requirement, threshold, yes, no, low, high, op=">="):
    code = f"def subject(value):\n    if value {op} {threshold}:\n        return {yes!r}\n    return {no!r}\n"
    alternate = ">" if op == ">=" else "<"
    return Fixture(fid, name, requirement, code,
        ((low, yes if op == "<=" else no), (high, no if op == "<=" else yes)),
        ((threshold, yes),), (
            FaultVariant(fid+"-boundary", "boundary", f"{op} {threshold}", f"{alternate} {threshold}", threshold, yes, "Equality at the specified threshold must follow the inclusive rule."),
            FaultVariant(fid+"-output", "output", f"return {yes!r}", "return None", low if op == "<=" else high, yes, "A qualifying input must return the specified value, not None.")))


FIXTURES = [
    numeric("shipping", "Shipping charge", "Orders of at least $50 ship free; otherwise shipping is $5.", 50, 0, 5, 20, 60),
    numeric("discount", "Discount eligibility", "An order of at least $100 earns a 10% discount; otherwise 0%.", 100, 10, 0, 40, 150),
    numeric("passing", "Passing grade", "A score of at least 50 passes; lower scores fail.", 50, True, False, 30, 80),
    numeric("adult", "Adult eligibility", "Age 18 or above is eligible; younger ages are ineligible.", 18, True, False, 12, 25),
    numeric("stock", "Reorder warning", "Stock of 5 units or fewer triggers reorder; above 5 does not.", 5, "reorder", "ok", 2, 10, "<="),
    numeric("fever", "Temperature alert", "A temperature of at least 38 triggers the example alert rule.", 38, "alert", "normal", 36, 40),
    numeric("overweight", "Parcel weight", "A parcel at most 20 kg is accepted; heavier parcels are rejected.", 20, "accept", "reject", 10, 30, "<="),
    numeric("freezing", "Freezing threshold", "A value at or below zero is classified frozen; above zero is liquid.", 0, "frozen", "liquid", -5, 5, "<="),
    numeric("bonus", "Reward points", "At least 200 points qualifies for a reward; otherwise no reward.", 200, "reward", "none", 100, 300),
    numeric("length", "Length validation", "A submitted length of at least 8 is accepted; shorter lengths are rejected.", 8, True, False, 4, 12),
]
for fid, name, minimum, short, long in [
    ("username", "Username length", 3, "ab", "alice"),
    ("reference", "Reference code length", 6, "ABC", "ABCDEFGH"),
]:
    code = f"def subject(value):\n    if len(value) >= {minimum}:\n        return True\n    return False\n"
    witness = "X" * minimum
    FIXTURES.append(Fixture(fid, name, f"A string with at least {minimum} characters is valid; shorter strings are invalid.", code,
        ((short, False), (long, True)), ((witness, True),), (
            FaultVariant(fid+"-boundary", "boundary", f">= {minimum}", f"> {minimum}", witness, True, "The minimum permitted length must be accepted."),
            FaultVariant(fid+"-output", "output", "return True", "return None", long, True, "A valid string must return True, not None."))))
CATALOG = {f.id: f for f in FIXTURES}
