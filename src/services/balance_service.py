
from models.balance_calculator import BalanceCalculator


class BalanceService:
    """Connect repositories with the balance calculator."""

    def __init__(
        self,
        shared_bill_repository,
        bill_share_repository,
        membership_repository,
        settlement_repository
    ):
        self.shared_bill_repository = shared_bill_repository
        self.bill_share_repository = bill_share_repository
        self.membership_repository = membership_repository
        self.settlement_repository = settlement_repository

        self.calculator = BalanceCalculator()

    def _to_dict(self, item):
        """Convert a model object to a dictionary if needed."""

        if isinstance(item, dict):
            return item

        return item.to_dict()

    def calculate_group_balances(self, group_id):
        """Calculate the net balance of every group member."""

        bills = self.shared_bill_repository.get_by_group(group_id)

        shared_bills = []
        bill_shares = []

        for bill in bills:
            bill_data = self._to_dict(bill)
            shared_bills.append(bill_data)

            bill_id = bill_data["bill_id"]

            shares = self.bill_share_repository.get_by_bill(
                bill_id
            )

            for share in shares:
                bill_shares.append(self._to_dict(share))

        memberships = self.membership_repository.get_by_group(
            group_id
        )

        settlements = []

        for settlement in self.settlement_repository.get_by_group(group_id):
            settlements.append(self._to_dict(settlement))

        return self.calculator.net_balances(
            group_id,
            shared_bills,
            bill_shares,
            memberships,
            settlements
        )

    def get_suggested_transfers(self, group_id):
        """Return the simplified transfers for a group."""

        balances = self.calculate_group_balances(group_id)

        return self.calculator.simplify_debts(balances)
