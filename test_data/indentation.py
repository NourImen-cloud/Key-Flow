class Calculator:
    def calculate_total(self, items: list[int]) -> int:
        total = 0
        for item in items:
            if item > 0:
                total += item
        return total
