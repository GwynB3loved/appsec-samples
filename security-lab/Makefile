# AI-assisted, reviewed by me, 8 Dec 2026.
#
# Make targets for the local AppSec lab. Each target calls one script in ./scripts.
#   make up                    start VAmPI and its fixed twin (internal network, no published port)
#   make sca                   Trivy, then Dependency-Check (no network)
#   make sast                  Semgrep CE with local rules (no network)
#   make dast                  ZAP passive baseline of vampi
#   make dast TARGET=vampi-fixed
#   make down                  remove the lab containers and the lab network (no prune)
#   make all                   up, sca, sast, dast, then down

SHELL := /bin/bash
TARGET ?= vampi

.NOTPARALLEL:
.PHONY: help up sca sast dast down all

help:
	@sed -n '3,10p' Makefile

up:
	bash scripts/lab-up.sh

sca:
	bash scripts/sca.sh

sast:
	bash scripts/sast.sh

dast:
	bash scripts/dast.sh $(TARGET)

down:
	bash scripts/lab-down.sh

all: up sca sast dast down
