# EV Insights Dashboard - Development Utilities

.PHONY: install process dashboard test clean help

## Install dependencies
install:
	pip install -r requirements.txt

## Process raw data into analytics-ready format
process:
	python -m src.analysis.prepare --verbose

## Launch Streamlit dashboard
dashboard:
	streamlit run src/app/streamlit_app.py

## Run tests
test:
	python -m pytest tests/ -v

## Clean processed data and cache
clean:
	rm -rf data/processed/*.csv
	rm -rf __pycache__
	rm -rf .pytest_cache

## Show this help message
help:
	@echo "Available commands:"
	@echo "  install     - Install Python dependencies"
	@echo "  process     - Process raw EV data into analytics format"
	@echo "  dashboard   - Launch interactive Streamlit dashboard"
	@echo "  test        - Run unit tests"
	@echo "  clean       - Remove processed data and cache files"
	@echo "  help        - Show this help message"

## Quick start: setup and launch
quickstart: install process dashboard