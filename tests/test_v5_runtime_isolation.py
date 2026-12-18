import pytest

from app.config import Settings
from app.services.runtime_isolation import validate_runtime


def v5_settings():
    return Settings(
        _env_file=None,
        deployment_generation='v5',
        gcp_project_id='synthetic-project',
        gcp_region='asia-south1',
        app_secret_key='v' * 48,
        bigquery_dataset='gst_easy_v4_finance_analytics',
        gst_dataset_prefix='gst_easy_v4_',
        gcs_bucket_name='synthetic-project-gst-easy-v4-documents',
        gst_bills_queue='projects/synthetic-project/locations/asia-south1/queues/gst-easy-v5-bills',
        auth_mail_queue='projects/synthetic-project/locations/asia-south1/queues/gst-easy-v5-auth',
        gst_bills_worker_account='gst-easy-v5-api@synthetic-project.iam.gserviceaccount.com',
        auth_worker_account='gst-easy-v5-api@synthetic-project.iam.gserviceaccount.com',
    )


def test_v5_requires_own_identity_and_queues_with_approved_tenant_store():
    validate_runtime(v5_settings())


@pytest.mark.parametrize('key,value', [
    ('bigquery_dataset', 'finance_analytics'),
    ('gst_dataset_prefix', 'gst_easy_v3_'),
    ('gcs_bucket_name', 'synthetic-project-gst-easy-v3-documents'),
    ('gst_bills_queue', 'projects/synthetic-project/locations/asia-south1/queues/gst-easy-v4-bills'),
    ('auth_worker_account', 'gst-easy-v4-api@synthetic-project.iam.gserviceaccount.com'),
    ('auth_public_url', 'https://gst-easy-v4-web-synthetic.a.run.app'),
    ('app_secret_key', 'development-only-change-me'),
    ('demo_fallback', True),
])
def test_v5_fails_closed_for_wrong_resources_callbacks_and_insecure_defaults(key, value):
    settings = v5_settings()
    setattr(settings, key, value)
    with pytest.raises(RuntimeError):
        validate_runtime(settings)
