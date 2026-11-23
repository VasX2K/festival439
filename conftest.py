import os
import django
import pytest
from django.test.utils import setup_test_environment, setup_databases, teardown_databases

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
os.environ['FESTIVAL_TOOLBAR'] = '0'
django.setup()


@pytest.fixture(scope='session', autouse=True)
def django_database():
    setup_test_environment()
    config = setup_databases(verbosity=0, interactive=False)
    yield
    teardown_databases(config, verbosity=0)
