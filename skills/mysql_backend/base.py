"""Pure Python MySQL driver for a compiler-free Windows installation."""
import pymysql
pymysql.install_as_MySQLdb()
# Django checks the mysqlclient version, although PyMySQL implements its interface.
pymysql.version_info = (2, 2, 7, 'final', 0)
from django.db.backends.mysql.base import DatabaseWrapper  # noqa: E402,F401
