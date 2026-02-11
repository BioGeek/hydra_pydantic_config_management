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

## Versioned Config (Model 1 → 2 → 3)

The `pydantic_hydra` example uses a versioned model schema so old configs can be migrated to the latest format. Each version adds or changes fields.

| Version | YAML | Schema |
|---------|------|--------|
| **Model1** (`v: 1.0`) | `resnet_v1.yaml` | `type`, `num_layers`, `width`, `zoom` |
| **Model2** (`v: 2.0`) | `resnet_v2.yaml` | + `context` (width ≥ 5) |
| **Model3** (`v: 3.0`) | `resnet_v3.yaml` | + `new_context` (512–1300) |

**How it works:**

1. **Discriminator:** The `v` field selects the schema (`Model1`, `Model2`, or `Model3`).

2. **Registry:** `Model(**kwargs)` uses `fake_registry[v]` to instantiate the right class.

3. **Migration:** `migrate_to_latest()` calls `to_next()` on each version until the latest:
   - Model1→2: `model_dump()`, drop `v`, pass to `Model2`
   - Model2→3: map `context` → `new_context` (ensure ≥ 512 for Model3)

4. **Hydra configs:** `model: resnet_v1` loads v1, `model: resnet_v3` loads v3. Old YAML can be migrated at runtime.

**Workflow example — migrating from v1 when you added `width ≥ 5` in v2**

You have `resnet_v1.yaml` (v1, `width: 10`). Model2 adds `width ≥ 5`. To use the old config with the new schema:

```bash
cd pydantic_hydra

# 1. Run with old template — migration happens automatically
python example.py model=resnet_v1
# → Loads v1, migrates to Model3. Works because width=10 ≥ 5.

# 2. If resnet_v1 had width=3 (invalid for v2: width must be ≥ 5), override:
python example.py model=resnet_v1 model.width=10

# 3. Re-run from a saved Hydra output (e.g. old run that used v1)
python example.py --config-path outputs/example/2022-03-10_12-51-45/.hydra/ --config-name config
# → Same automatic migration when loading the saved config.
```

Migration runs at load time. No separate migration command.

```yaml
# resnet_v1.yaml
type: resnet
num_layers: 50
width: 10
v: 1.0

# resnet_v2.yaml
type: resnet
num_layers: 50
width: 10
context: 256
v: 2.0

# resnet_v3.yaml
type: resnet
num_layers: 50
width: 10
new_context: 1024
v: 3.0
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
