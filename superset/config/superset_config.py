import os

SECRET_KEY = '054208afcd4ec2e72c325031ba39fc835356ff6bfe672150b26a82837148a698'

SQLALCHEMY_DATABASE_URI = 'postgresql://superset:superset@superset_db:5432/superset'

FEATURE_FLAGS = {
    "ENABLE_TEMPLATE_PROCESSING": True,
    "DASHBOARD_CROSS_FILTERS": True,
}

PUBLIC_ROLE_LIKE = 'Gamma'
WTF_CSRF_ENABLED = False
ENABLE_PROXY_FIX = True
TALISMAN_ENABLED = False

ENABLE_CORS = True
CORS_OPTIONS = {
    'supports_credentials': True,
    'allow_headers': ['*'],
    'resources': ['*'],
    'origins': ['*']
}