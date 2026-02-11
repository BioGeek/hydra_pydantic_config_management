# Hydra & Pydantic Config Management

Configuration management for ML experiments using [Hydra](https://hydra.cc/) and [Pydantic](https://docs.pydantic.dev/). Based on [Suneeta Mall's blog post](https://suneeta-mall.github.io/blog/2023/11/12/hydra-pydantic-config-management/) (November 2023), updated for **Pydantic v2** and **Hydra 1.3**.

---

## Progression

```
hydra/              →  Hydra-only (templating, composition)
pydantic/           →  Pydantic-only (validation)
pydantic_hydra/     →  Hydra + Pydantic (best of both)
```

### Hydra-only (`hydra/`)

Dataclass structured config with `ConfigStore`. Multi-run, sweeps, interpolation, config groups.

```bash
cd hydra
python my_app.py db.user=suneeta
python my_app.py db=postgresql schema=school,support,warehouse --multirun
```

### Pydantic-only (`pydantic/`)

Validation without config loading. Use when config comes from CLI, env, or manual dict.

| File | Purpose |
|------|---------|
| `model.py` | BaseModel, `field_validator`, `Annotated` types |
| `model_dc.py` | Pydantic dataclass |
| `dynamic.py` | Derived fields via validator |

```bash
cd pydantic
python model.py  # JSON schema
python model_dc.py
python dynamic.py
```

### Hydra + Pydantic (`pydantic_hydra/`)

**Integration pattern:** Hydra composes from YAML; Pydantic validates and deserializes.

```python
cfg_dict = OmegaConf.to_container(cfg, resolve=True)
r_model = Config(
    dataset=Dataset(**cfg_dict["dataset"]),
    model=Model(**cfg_dict["model"]),
    secrets=Secrets(**cfg_dict["secrets"]),
)
```

*(Manual construction is needed for nested models with custom `__new__`—Pydantic v2’s validation path doesn’t pass kwargs correctly.)*

Versioned config (Model1→2→3), schema export, `BaseSettings` for secrets.

```bash
cd pydantic_hydra
python example.py model=resnet_v3
python example.py model=resnet_v3 +model.zoom=25
python example.py model.context=512 dataset.name=IMAGENET +model.zoom=21
python example.py --config-path outputs/example/2022-03-10_12-51-45/.hydra/ --config-name config
```

---

## Comparison

| Aspect | Hydra | Pydantic | Hydra + Pydantic |
|--------|-------|----------|------------------|
| Config source | YAML | Dict, env | YAML |
| Composition | Yes | No | Yes |
| Validation | Basic | Strong | Strong |
| Path, Union, etc. | No | Yes | Yes |

---

## Changes Since the Article (November 2023)

The blog used **Pydantic v1** and **Hydra 1.0/1.1**. This repo uses **Pydantic v2** and **Hydra 1.3+**.

### Pydantic v1 → v2

| v1 | v2 |
|----|----|
| `@validator("field")` | `@field_validator("field")` |
| `class Config:` | `model_config = ConfigDict(...)` |
| `conint(ge=3)` | `Annotated[int, Field(ge=3)]` |
| `BaseSettings` (pydantic) | `pydantic-settings` package |
| `model.dict()` | `model.model_dump()` |
| `Model.schema_json()` | `Model.model_json_schema()` |

### Hydra 1.0/1.1 → 1.3

| Change | Purpose |
|--------|---------|
| `version_base="1.3"` | Explicit version, avoids warnings |
| `config`→`base_config`, `mysql`→`base_mysql` | Avoid automatic schema matching (deprecated) |
| `- _self_` in defaults | Composition order |

### Other

- **Model2→Model3:** `max(self.context, 512)` when `context` < 512
- **Config.model:** `Union[Model1, Model2, Model3]` for correct typing
- **Config construction:** Build from nested dicts for Pydantic v2 validation
