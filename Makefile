.PHONY: demo test list demo-all site

demo:
	python clawbio.py run pharmgx --demo

test:
	python -m pytest -v

list:
	python clawbio.py list

demo-all:
	python clawbio.py run pharmgx --demo
	python clawbio.py run equity --demo
	python clawbio.py run nutrigx --demo
	python clawbio.py run metagenomics --demo
	python clawbio.py run compare --demo
	python clawbio.py run rnaseq --demo

# The whole deployable site (root pages + docs at docs/) in site/.output: site/scripts/build.mts.
site:
	cd site && npm ci && npm run build
