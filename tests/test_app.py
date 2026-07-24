import os
import unittest
from datetime import date

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
os.environ['DATABASE_URL'] = f'sqlite:///{os.path.join(BASE_DIR, "instance", "test_obituary_platform.db")}'

from app import app, db, Obituary


class ObituaryPlatformTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()
        with app.app_context():
            db.drop_all()
            db.create_all()

    def tearDown(self):
        with app.app_context():
            db.session.remove()
            db.drop_all()

    def test_home_page_renders_form(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn('Submit Obituary', response.get_data(as_text=True))

    def test_submit_obituary_creates_record(self):
        response = self.client.post('/submit_obituary', data={
            'name': 'Jane Doe',
            'date_of_birth': '1950-01-01',
            'date_of_death': '2024-02-03',
            'content': 'Jane Doe was a beloved member of the community and will be greatly missed.',
            'author': 'A. Writer',
        }, follow_redirects=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn('All Obituaries', response.get_data(as_text=True))

        with app.app_context():
            records = Obituary.query.all()
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0].name, 'Jane Doe')

    def test_invalid_submission_is_rejected(self):
        response = self.client.post('/submit_obituary', data={
            'name': '',
            'date_of_birth': 'not-a-date',
            'date_of_death': '2024-02-03',
            'content': 'short',
            'author': 'A. Writer',
        })

        self.assertEqual(response.status_code, 400)
        self.assertIn('Please correct the highlighted issues', response.get_data(as_text=True))

    def test_detail_page_shows_seo_metadata(self):
        with app.app_context():
            obituary = Obituary(
                name='John Doe',
                date_of_birth=date(1950, 1, 1),
                date_of_death=date(2024, 2, 3),
                content='A cherished friend and mentor.',
                author='A. Writer',
                slug='john-doe-20240203'
            )
            db.session.add(obituary)
            db.session.commit()

        response = self.client.get('/obituary/john-doe-20240203')
        self.assertEqual(response.status_code, 200)
        self.assertIn('og:title', response.get_data(as_text=True))
        self.assertIn('application/ld+json', response.get_data(as_text=True))


if __name__ == '__main__':
    unittest.main()
