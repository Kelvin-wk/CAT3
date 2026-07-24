import os
import re
from datetime import datetime, timezone

from flask import Flask, redirect, render_template, request, url_for
from flask_sqlalchemy import SQLAlchemy

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, 'instance')
DATABASE_PATH = os.path.join(INSTANCE_DIR, 'obituary_platform.db')

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv(
    'DATABASE_URL',
    f'sqlite:///{DATABASE_PATH}'
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


class Obituary(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=False)
    date_of_death = db.Column(db.Date, nullable=False)
    content = db.Column(db.Text, nullable=False)
    author = db.Column(db.String(100), nullable=False)
    submission_date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    slug = db.Column(db.String(255), unique=True, nullable=False)


def initialize_database():
    database_uri = app.config.get('SQLALCHEMY_DATABASE_URI', '')
    if database_uri.startswith('sqlite:///'):
        database_path = database_uri[len('sqlite:///'):]
        if database_path != ':memory:':
            database_dir = os.path.dirname(database_path)
            if database_dir:
                os.makedirs(database_dir, exist_ok=True)

    with app.app_context():
        db.create_all()


initialize_database()


def generate_slug(name, timestamp=None):
    base_slug = re.sub(r'[^a-zA-Z0-9]+', '-', name.lower()).strip('-') or 'obituary'
    if timestamp is None:
        timestamp = datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')
    return f'{base_slug}-{timestamp}'


def ensure_unique_slug(name, timestamp=None):
    slug = generate_slug(name, timestamp)
    existing = Obituary.query.filter_by(slug=slug).first()
    if existing is None:
        return slug

    suffix = 2
    while True:
        candidate = f'{slug}-{suffix}'
        if Obituary.query.filter_by(slug=candidate).first() is None:
            return candidate
        suffix += 1


def parse_date(value):
    if not value:
        raise ValueError('Date is required')
    try:
        return datetime.strptime(value, '%Y-%m-%d').date()
    except ValueError as exc:
        raise ValueError('Invalid date format') from exc


def validate_form(form_data):
    errors = []
    name = (form_data.get('name') or '').strip()
    content = (form_data.get('content') or '').strip()
    author = (form_data.get('author') or '').strip()

    if len(name) < 2:
        errors.append('Name is required and must be at least 2 characters long.')

    try:
        birth_date = parse_date(form_data.get('date_of_birth'))
    except ValueError as exc:
        errors.append(str(exc))
        birth_date = None

    try:
        death_date = parse_date(form_data.get('date_of_death'))
    except ValueError as exc:
        errors.append(str(exc))
        death_date = None

    if birth_date and death_date and death_date < birth_date:
        errors.append('Date of death cannot be earlier than date of birth.')

    if len(content) < 20:
        errors.append('Obituary content must be at least 20 characters long.')
    elif len(content) > 4000:
        errors.append('Obituary content must be 4000 characters or fewer.')

    if len(author) < 2:
        errors.append('Author name is required.')

    return errors


@app.route('/')
def home():
    return render_template('obituary_form.html', form_data={}, errors=[])


@app.route('/submit_obituary', methods=['POST'])
def submit_obituary():
    form_data = request.form.to_dict()
    errors = validate_form(form_data)

    if errors:
        return render_template(
            'obituary_form.html',
            form_data=form_data,
            errors=errors,
            page_title='Submit an Obituary'
        ), 400

    try:
        birth_date = parse_date(form_data.get('date_of_birth'))
        death_date = parse_date(form_data.get('date_of_death'))
    except ValueError:
        return render_template(
            'obituary_form.html',
            form_data=form_data,
            errors=['Please correct the highlighted issues and try again.'],
            page_title='Submit an Obituary'
        ), 400

    obituary = Obituary(
        name=form_data['name'].strip(),
        date_of_birth=birth_date,
        date_of_death=death_date,
        content=form_data['content'].strip(),
        author=form_data['author'].strip(),
        slug=ensure_unique_slug(form_data['name'].strip(), datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S'))
    )

    db.session.add(obituary)
    db.session.commit()

    return redirect(url_for('view_obituaries'))


@app.route('/view_obituaries')
def view_obituaries():
    page = request.args.get('page', 1, type=int)
    records = Obituary.query.order_by(Obituary.submission_date.desc()).paginate(
        page=page,
        per_page=5,
        error_out=False
    )

    return render_template(
        'view_obituaries.html',
        records=records,
        page_title='All Obituaries'
    )


@app.route('/obituary/<slug>')
def obituary_detail(slug):
    obituary = Obituary.query.filter_by(slug=slug).first_or_404()
    summary = ' '.join(obituary.content.split())[:160]
    share_url = request.url_root.rstrip('/') + url_for('obituary_detail', slug=obituary.slug)

    return render_template(
        'obituary_detail.html',
        obituary=obituary,
        summary=summary,
        share_url=share_url,
        page_title=f'{obituary.name} | Obituary'
    )


if __name__ == '__main__':
    app.run(debug=True)