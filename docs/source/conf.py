# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

project = "FLYNC"
copyright = "2025, Iago Alvarez"
author = "Iago Alvarez"
release = "0.1"

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration


extensions = [
    "sphinx.ext.duration",
    "sphinx.ext.doctest",
    "sphinx.ext.autodoc",
    "sphinx.ext.intersphinx",
    "sphinx.ext.autosummary",
    "sphinxcontrib.autodoc_pydantic",
    "sphinx_copybutton",
    "myst_parser",
]

templates_path = ["_templates"]
exclude_patterns = []


autodoc_typehints = (
    "signature"  # Forces types to appear in signatures (may help with resolving)
)
autodoc_typehints_format = (
    "short"  # Shortens paths (e.g., `phy.BaseT1` instead of full module path)
)
autodoc_default_options = {
    "members": False,
    "show-inheritance": True,
}

python_use_unqualified_type_names = (
    True  # Helps Sphinx resolve local types without full paths
)


# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

autosummary_generate = True  # Automatically generate .rst files for autosummary
add_module_names = False  # Omit module names in class signatures (optional)
html_theme = "furo"
html_theme_options = {
    "sidebar_hide_name": True,
}
html_logo = "_static/images/flync_logo.svg"  # Path is relative to the docs source dir
html_static_path = ["_static"]
html_title = "FLYNC Documentation"
html_favicon = "_static/images/flync_logo.svg"  # or favicon.png
html_css_files = ["custom.css"]


def setup(app):
    app.add_css_file("custom.css")


autodoc_pydantic_field_doc_policy = "description"
