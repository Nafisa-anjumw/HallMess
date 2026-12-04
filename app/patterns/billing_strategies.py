from abc import ABC, abstractmethod

class RateStrategy(ABC):
    """STRATEGY pattern (behavioral): interchangeable bill-calculation rules."""
    @abstractmethod
    def compute(self, total_cost, meal_counts):
        """meal_counts: {member_id: meals}. Returns {member_id: bill}."""

class UniformRate(RateStrategy):
    def compute(self, total_cost, meal_counts):
        meals = sum(meal_counts.values())
        rate = total_cost / meals if meals else 0
        return {m: round(c * rate, 2) for m, c in meal_counts.items()}

class FixedPlusVariable(RateStrategy):
    """Part of the cost (gas, cook salary) is split equally, the rest by meals."""
    def __init__(self, fixed_fraction=0.3):
        if not 0 <= fixed_fraction <= 1:
            raise ValueError("fixed_fraction must be within 0..1")
        self.fixed_fraction = fixed_fraction

    def compute(self, total_cost, meal_counts):
        n = len(meal_counts)
        fixed_share = total_cost * self.fixed_fraction / n if n else 0
        variable = UniformRate().compute(total_cost * (1 - self.fixed_fraction), meal_counts)
        return {m: round(fixed_share + v, 2) for m, v in variable.items()}

class Subsidized(RateStrategy):
    """Hall subsidy (BDT per member) deducted from every bill, never below zero."""
    def __init__(self, subsidy_per_member=100):
        self.subsidy = subsidy_per_member

    def compute(self, total_cost, meal_counts):
        base = UniformRate().compute(total_cost, meal_counts)
        return {m: round(max(0, b - self.subsidy), 2) for m, b in base.items()}

STRATEGIES = {"uniform": UniformRate, "fixed_plus_variable": FixedPlusVariable, "subsidized": Subsidized}
