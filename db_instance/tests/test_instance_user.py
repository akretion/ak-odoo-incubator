# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestInstanceUser(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Users = cls.env["res.users"]
        cls.env.company.country_id = cls.env.ref("base.fr")

    def _master_user(self, email="jean@afocg.example.com"):
        return self.Users.new(
            {"login": "jean@afocg.example.com", "name": "Jean", "email": email}
        )

    def _existing_user(self, **vals):
        return self.Users.create(
            {"login": "jean@afocg.example.com", "name": "Jean", **vals}
        )

    def test_create_takes_master_email_and_company_country(self):
        user = self.Users._get_or_create_instance_user_from_master(self._master_user())
        self.assertEqual(user.email, "jean@afocg.example.com")
        self.assertEqual(user.country_id, self.env.ref("base.fr"))

    def test_existing_user_takes_new_master_email(self):
        existing = self._existing_user(email="old@afocg.example.com")
        user = self.Users._get_or_create_instance_user_from_master(self._master_user())
        self.assertEqual(user, existing)
        self.assertEqual(user.email, "jean@afocg.example.com")

    def test_master_without_email_keeps_existing_email(self):
        self._existing_user(email="old@afocg.example.com")
        user = self.Users._get_or_create_instance_user_from_master(
            self._master_user(email=False)
        )
        self.assertEqual(user.email, "old@afocg.example.com")

    def test_existing_user_without_country_takes_company_country(self):
        self._existing_user()
        user = self.Users._get_or_create_instance_user_from_master(self._master_user())
        self.assertEqual(user.country_id, self.env.ref("base.fr"))

    def test_existing_user_keeps_its_country(self):
        self._existing_user(country_id=self.env.ref("base.be").id)
        user = self.Users._get_or_create_instance_user_from_master(self._master_user())
        self.assertEqual(user.country_id, self.env.ref("base.be"))
