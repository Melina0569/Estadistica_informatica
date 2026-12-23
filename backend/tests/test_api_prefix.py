import unittest

from flask import Flask

from routes.correcciones import correcciones_bp
from routes.dashboard import dashboard_bp
from routes.estudiantes import estudiante_bp


class ApiPrefixTests(unittest.TestCase):
    def test_registered_backend_routes_use_api_prefix_once(self):
        app = Flask(__name__)
        app.register_blueprint(estudiante_bp)
        app.register_blueprint(dashboard_bp)
        app.register_blueprint(correcciones_bp)

        route_paths = {
            rule.rule
            for rule in app.url_map.iter_rules()
            if rule.endpoint != "static"
        }

        self.assertTrue(route_paths)
        self.assertTrue(all(path.startswith("/api/") for path in route_paths))
        self.assertFalse(any(path.startswith("/api/api/") for path in route_paths))
        self.assertIn("/api/estudiantes", route_paths)
        self.assertIn("/api/consultas/estudiantes", route_paths)
        self.assertIn("/api/dashboard/resumen", route_paths)
        self.assertIn("/api/correcciones/inconsistencias", route_paths)
        self.assertNotIn("/api/base-datos/reiniciar", route_paths)
