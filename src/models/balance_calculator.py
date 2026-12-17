
from decimal import Decimal, ROUND_HALF_UP


class BalanceCalculator:
    """Calculate group balances and simplify debts."""

    def _to_decimal(self, amount):
        return Decimal(str(amount)).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )

    def _is_deleted(self, value):
        return str(value).lower() in ("true", "1")

    def net_balances(
        self,
        group_id,
        shared_bills,
        bill_shares,
        memberships,
        settlements=None
    ):
        """
        Calculate each member's net balance.

        Positive = member should receive money.
        Negative = member owes money.
        """

        if settlements is None:
            settlements = []

        group_id = str(group_id)
        balances = {}

        # Initialize all members in the group.
        for membership in memberships:
            if str(membership["group_id"]) == group_id:
                member_id = str(membership["membership_id"])

                if member_id in balances:
                    raise ValueError("Duplicate membership ID.")

                balances[member_id] = Decimal("0.00")

        # Find active bills in this group.
        active_bills = {}

        for bill in shared_bills:
            if str(bill["group_id"]) != group_id:
                continue

            if self._is_deleted(bill.get("is_deleted", "0")):
                continue

            bill_id = str(bill["bill_id"])

            if bill_id in active_bills:
                raise ValueError("Duplicate bill ID.")

            active_bills[bill_id] = bill

        # Add the amount paid by each member.
        for bill_id, bill in active_bills.items():
            payer_id = str(bill["paid_by"])
            total = self._to_decimal(bill["total_amount"])

            if payer_id not in balances:
                raise ValueError("Bill payer is not a group member.")

            if total <= 0:
                raise ValueError("Bill amount must be positive.")

            balances[payer_id] += total

        # Subtract each member's share.
        shares_total = {}
        seen_shares = set()

        for bill_id in active_bills:
            shares_total[bill_id] = Decimal("0.00")

        for share in bill_shares:
            bill_id = str(share["bill_id"])

            if bill_id not in active_bills:
                continue

            member_id = str(share["member_id"])
            amount = self._to_decimal(share["amount_owed"])

            if member_id not in balances:
                raise ValueError("Share member is not in the group.")

            if amount < 0:
                raise ValueError("Share cannot be negative.")

            share_key = (bill_id, member_id)

            if share_key in seen_shares:
                raise ValueError("Duplicate member share.")

            seen_shares.add(share_key)

            shares_total[bill_id] += amount
            balances[member_id] -= amount

        # Check that every bill is fully divided.
        for bill_id, bill in active_bills.items():
            total = self._to_decimal(bill["total_amount"])

            if shares_total[bill_id] != total:
                raise ValueError(
                    "Bill shares must equal the total bill amount."
                )

        # Apply confirmed settlements.
        for settlement in settlements:
            if str(settlement["group_id"]) != group_id:
                continue

            if str(settlement["status"]).lower() != "confirmed":
                continue

            payer_id = str(settlement["payer_id"])
            payee_id = str(settlement["payee_id"])
            amount = self._to_decimal(settlement["amount"])

            if payer_id not in balances or payee_id not in balances:
                raise ValueError("Invalid settlement members.")

            if payer_id == payee_id:
                raise ValueError("Members cannot settle with themselves.")

            if amount <= 0:
                raise ValueError("Settlement must be positive.")

            if balances[payer_id] >= 0:
                raise ValueError("Payer does not owe money.")

            if balances[payee_id] <= 0:
                raise ValueError("Payee should receive money.")

            if amount > min(
                -balances[payer_id],
                balances[payee_id]
            ):
                raise ValueError("Settlement exceeds outstanding balance.")

            balances[payer_id] += amount
            balances[payee_id] -= amount

        # All group balances must add up to zero.
        total_balance = sum(
            balances.values(),
            Decimal("0.00")
        )

        if total_balance != Decimal("0.00"):
            raise ValueError(
                "Group balances do not equal zero."
            )

        return balances

    def simplify_debts(self, balances):
        """
        Find the minimum number of transfers needed
        to settle all net balances.
        """

        members = []
        amounts = []

        for member_id, balance in balances.items():
            amount = self._to_decimal(balance)

            if amount != Decimal("0.00"):
                members.append(member_id)
                amounts.append(amount)

        if sum(amounts, Decimal("0.00")) != Decimal("0.00"):
            raise ValueError("Balances must add up to zero.")

        best_transfers = None

        def find_transfers(start, current_transfers):
            nonlocal best_transfers

            # Skip members whose balances are settled.
            while start < len(amounts) and amounts[start] == 0:
                start += 1

            # All balances are settled.
            if start == len(amounts):
                if (
                    best_transfers is None
                    or len(current_transfers) < len(best_transfers)
                ):
                    best_transfers = list(current_transfers)

                return

            # Stop if this path cannot improve the result.
            if (
                best_transfers is not None
                and len(current_transfers) >= len(best_transfers)
            ):
                return

            used_amounts = set()

            for i in range(start + 1, len(amounts)):

                # Only match opposite balances.
                if amounts[start] * amounts[i] >= 0:
                    continue

                # Avoid trying the same balance more than once.
                if amounts[i] in used_amounts:
                    continue

                used_amounts.add(amounts[i])

                first_amount = amounts[start]
                second_amount = amounts[i]

                transfer_amount = min(
                    abs(first_amount),
                    abs(second_amount)
                )

                # Determine who pays and who receives.
                if first_amount < 0:
                    transfer = {
                        "from": members[start],
                        "to": members[i],
                        "amount": transfer_amount
                    }
                else:
                    transfer = {
                        "from": members[i],
                        "to": members[start],
                        "amount": transfer_amount
                    }

                # Settle the second member.
                # Keep the remaining balance with the first member.
                amounts[start] += amounts[i]
                amounts[i] = Decimal("0.00")

                current_transfers.append(transfer)

                # Continue with the remaining balance.
                find_transfers(start, current_transfers)

                # Restore original values for backtracking.
                current_transfers.pop()
                amounts[start] = first_amount
                amounts[i] = second_amount

        find_transfers(0, [])

        return best_transfers if best_transfers is not None else []
