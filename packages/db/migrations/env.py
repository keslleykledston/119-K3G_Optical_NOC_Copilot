from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from db.base import Base
from db.config import get_database_url
from db import models  # noqa: F401
from db import models_topology  # noqa: F401
from db import models_incidents  # noqa: F401
from db import models_correlation  # noqa: F401
from db import models_knowledge  # noqa: F401
from db import models_inventory  # noqa: F401
from db import models_runbook  # noqa: F401
from db import models_ai  # noqa: F401
from db import models_rca  # noqa: F401
from db import models_case_similarity  # noqa: F401
from db import models_optical_health  # noqa: F401
from db import models_notifications  # noqa: F401
from db import models_tenant  # noqa: F401
from db import models_integrations  # noqa: F401
from db import models_autonomous  # noqa: F401
from db import models_briefings  # noqa: F401
from db import models_data_quality  # noqa: F401
from db import models_services  # noqa: F401
from db import models_graph  # noqa: F401
from db import models_drift  # noqa: F401
from db import models_learning  # noqa: F401
from db import models_geomaps  # noqa: F401
from db import models_alarm_identity  # noqa: F401

config = context.config
config.set_main_option("sqlalchemy.url", get_database_url())

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
