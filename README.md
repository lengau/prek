# prek snap

A fast Git hook manager written in Rust, designed as a drop-in alternative to `pre-commit`, reimagined.

- Upstream project: https://github.com/j178/prek
- Website: https://prek.j178.dev/

## Installation

```bash
sudo snap install prek
```

## Optional interfaces

Depending on the repositories and hooks you run, you may want to connect optional interfaces:

```bash
sudo snap connect prek:ssh-keys
sudo snap connect prek:removable-media
```

## `pre-commit` alias

This snap also provides a `prek.pre-commit` app. You can alias it to `pre-commit` if you want a drop-in CLI replacement:

```bash
sudo snap alias prek.pre-commit pre-commit
```
