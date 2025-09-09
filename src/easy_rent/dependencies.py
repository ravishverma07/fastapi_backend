from database_service.connection import DbInitiator
from easy_rent.config import APPLICATION_SETTINGS, database_setting

_db_init = DbInitiator(
    APPLICATION_SETTINGS.deployment_name,
    APPLICATION_SETTINGS.worker_count,
    database_setting.DATABASE_URL,
)

connection_factory = _db_init.connection_factory
database_connect = _db_init.database_connect
get_engine = _db_init.get_engine
