# Minimal makefile for Sphinx documentation
#

# You can set these variables from the command line, and also
# from the environment for the first two.
SPHINXOPTS    ?=
SPHINXBUILD   ?= poetry run python -m sphinx.cmd.build
SOURCEDIR     = source
BUILDDIR      = build/html
EXAMPLE_NAME  = flync_example
EXAMPLE_SOURCE= ../examples/
EXAMPLE_DST	  = ./source/_static/

# Put it first so that "make" without argument is like "make help".
help:
	@$(SPHINXBUILD) -M help "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS) $(O)

.PHONY: help Makefile

html:
	cp -a $(EXAMPLE_SOURCE)$(EXAMPLE_NAME) $(EXAMPLE_DST)
	@$(SPHINXBUILD) -b html "$(SOURCEDIR)" "$(BUILDDIR)"
	rm -r $(EXAMPLE_DST)$(EXAMPLE_NAME)
