from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestWalletPatientSearch(TransactionCase):
    """Ronda Salud (Nacho, 3-12-2026): find wallet records by patient name and show the
    patient instead of the bare wallet number."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.patient = cls.env["res.partner"].create({"name": "Zenobia Quintanilla Prueba"})
        cls.other = cls.env["res.partner"].create({"name": "Otro Paciente Distinto"})
        Account = cls.env["patient.wallet.account"]
        cls.account = Account.create({"patient_id": cls.patient.id})
        cls.other_account = Account.create({"patient_id": cls.other.id})

    def _search_arch(self, model):
        return self.env[model].get_view(view_type="search")["arch"]

    def test_wallet_label_shows_the_patient(self):
        self.assertIn(self.patient.name, self.account.display_name)
        self.assertIn(self.account.name, self.account.display_name)

    def test_wallet_is_found_by_patient_name_in_selectors(self):
        found = self.env["patient.wallet.account"].name_search("Quintanilla")
        self.assertEqual([r[0] for r in found], [self.account.id])

    def test_wallet_is_still_found_by_its_number(self):
        found = self.env["patient.wallet.account"].name_search(self.other_account.name)
        self.assertIn(self.other_account.id, [r[0] for r in found])

    def test_account_search_by_patient(self):
        arch = self._search_arch("patient.wallet.account")
        self.assertIn('name="patient_id"', arch)

    def test_move_search_by_patient(self):
        arch = self._search_arch("patient.wallet.move")
        self.assertIn('name="account_id"', arch)

    def test_funding_search_by_patient(self):
        arch = self._search_arch("patient.wallet.funding")
        self.assertIn('name="patient_id"', arch)

    def test_statement_search_by_patient(self):
        arch = self._search_arch("patient.wallet.statement")
        self.assertIn('name="patient_id"', arch)

    def test_allocation_search_by_patient(self):
        arch = self._search_arch("patient.wallet.expense.allocation")
        self.assertIn("line_ids", arch)

    def test_allocation_found_by_patient_of_a_line(self):
        Allocation = self.env["patient.wallet.expense.allocation"]
        Line = self.env["patient.wallet.expense.allocation.line"]
        allocation = Allocation.create({"description": "Gasto prueba", "total_amount": 10.0})
        Line.create({
            "allocation_id": allocation.id, "patient_id": self.patient.id,
            "account_id": self.account.id, "amount": 10.0,
        })
        found = Allocation.search([("line_ids.patient_id.name", "ilike", "Quintanilla")])
        self.assertEqual(found, allocation)

    def test_balance_filters_exist_in_account_search(self):
        arch = self._search_arch("patient.wallet.account")
        for name in ("with_balance", "negative_balance", "open"):
            self.assertIn(name, arch)

    def test_balance_list_action_shows_patient_and_balance(self):
        action = self.env.ref("cs_purse_pocket.action_patient_wallet_balances")
        self.assertEqual(action.res_model, "patient.wallet.account")
        arch = self.env["patient.wallet.account"].get_view(
            action.view_id.id or self.env.ref("cs_purse_pocket.view_patient_wallet_balance_tree").id,
            view_type="list")["arch"]
        self.assertIn('name="patient_id"', arch)
        self.assertIn('name="balance"', arch)
