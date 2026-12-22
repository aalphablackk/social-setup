from django.core.checks import Warning, register

from .document_views import DocumentExportUnavailable, load_document_class


@register()
def check_word_export_dependency(app_configs, **kwargs):
    try:
        load_document_class()
    except DocumentExportUnavailable:
        return [
            Warning(
                "Word export is unavailable because python-docx could not be imported.",
                hint="From the repository root, run: python -m pip install -r requirements.txt",
                id="content.W001",
            )
        ]
    return []
