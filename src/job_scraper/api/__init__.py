from flask import Flask

from config.settings import BASE_DIR


def create_app():
    app = Flask(
        __name__,
        template_folder=str(BASE_DIR),
        static_folder=str(BASE_DIR),
        static_url_path=""
    )

    from job_scraper.api.routes import api

    app.register_blueprint(api)

    return app
