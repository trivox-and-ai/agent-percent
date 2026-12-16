---
title: A separate build machine, the forge, that this project's server can reach
status: open
kind: money, account, credential
raised_by: the maintainer, admin session 2026-12-16 (`admin/sessions/2026-12-16-builds-and-forge.md`); filed by the pm
blocks: AP-49 (heavy jobs run on the forge); nothing else, the line keeps one heavy job at a time on the shared server
created: 2026-12-16
answered:
---

## What is needed

A separate computer for heavy jobs, called **the forge**, and a way for this project's server to reach it. In plain
steps:

1. **Choose the machine.** One of your own that can stay on, or a rented one (a cloud or dedicated server). Renting
   costs money, so the choice and the price are yours.
2. **At least:** 4 processor cores, 8 GB of memory, 60 GB of free disk on fast storage (SSD), a current 64-bit Linux,
   and Docker installed and running. More cores and memory make image builds and browser runs faster; the shared server
   has two cores today, which is what one heavy job fills.
3. **Create a limited user** for this project on the forge: no administrator rights, allowed to run Docker, with its
   own home folder for checkouts and build output. It needs no access to anything else of yours on that machine.
4. **Let the project's server log in as that user with an SSH key**, and only with the key (no password):
   - create a key pair for this purpose only, or let a session on the server create one and give you its public half;
   - put the public half into the forge user's `~/.ssh/authorized_keys`;
   - make sure the project's server can reach the forge's SSH port (for example over the same VPN), without opening it
     to the whole internet.
5. **Put the private key and the forge's address on the project's server only**: the private key into the server's
   `credentials/` folder of this project, and the address, port and user name into the server's private configuration
   (or the same `credentials/` folder). Never into the repository, a ticket, this file or an admin session record.
   Write here only that it is done.

## Why

The shared server has two processor cores, and its disk was 87 % full on 2026-12-16. One heavy job (an image build, a
test show, a browser run, a deploy, the testers' cases with real Docker) fills it, so the line runs one heavy job at a
time and the live show and the page compete with the builds for the same machine
(`docs/decisions/2026-12-16-one-heavy-build-light-beside.md`). With a forge, heavy jobs run there and only their
results come back, while the live show and the website stay on the production server.

Getting a machine, an account on it and a credential to reach it is money, an account and a credential, which only you
can provide (`RULES.md` §4).

## Cost

- Your own machine: no money beyond power; about an hour to create the user, install Docker and add the key.
- A rented machine with the minimum above: typically a small monthly fee from a cloud or dedicated-server provider;
  the price depends on the provider and is yours to choose. A monthly ceiling, if you set one, goes into your answer.

## Cheapest alternative

No forge: heavy jobs stay on the shared server, one at a time, with light work beside them. The line keeps working; it
is slower when several tickets wait for the heavy slot, and the live show shares the machine with every build.

## Answer

(written in the admin dialogue; never by the agent that raised the request)
