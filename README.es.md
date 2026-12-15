# AXIOMA — Motor de Verificación Formal Neuro-Simbólica

🌐 **[Read in English](README.md)** | 🇪🇸 **Español**

**Axioma** es un analizador estático neuro-simbólico que verifica formalmente código en Python, diseñado específicamente para detectar alucinaciones lógicas sutiles y violaciones de contratos introducidas por Modelos de Lenguaje Grandes (LLMs). En lugar de depender de linters heurísticos o pruebas aleatorias, Axioma traduce los Árboles de Sintaxis Abstracta (AST) de Python a restricciones de lógica de primer orden y utiliza el demostrador de teoremas **Z3 de Microsoft Research** para demostrar matemáticamente vulnerabilidades antes de ejecutar el código.

---

## ¿Por qué Axioma? (Comparativa)

| Capacidad | Linters Tradicionales (Pylint/Ruff) | Verificadores de Tipos (Mypy) | Pruebas Unitarias (Pytest) | **AXIOMA (Z3 SMT)** |
| :--- | :---: | :---: | :---: | :---: |
| Revisión de Sintaxis y Estilo | Sí | Parcial | No | Sí |
| Seguridad Estática de Tipos | No | Sí | No | Sí |
| **Generación Matemática de Contraejemplos** | No | No | Manual | **Automatizada (SMT)** |
| **Demostración de Ramas Imposibles (`UNSAT`)** | Básica | No | No | **Demostración Formal** |
| **Verificación de Contratos (`@ensures`)** | No | No | Solo en Ejecución | **Demostración Estática** |

---

## Arquitectura y Flujo CEGIS

```mermaid
flowchart LR
    A[Código Python / IA] --> B[Parser AST y Extractor de Contratos]
    B --> C[Motor de Ejecución Simbólica]
    C -->|Condiciones de Ruta y @ensures| D[Solucionador SMT Z3]
    D -->|SAT: Contraejemplo Hallado| E[Certificado Formal de Vulnerabilidad]
    D -->|UNSAT: Ruta Imposible| F[Alerta de Rama Muerta]
    D -->|Todas las Rutas Seguras| G[✔ Verificado Formalmente]
    E -->|Ciclo de Reparación CEGIS| A
```

---

## Inicio Rápido y Modos de Ejecución

```bash
pip install -r requirements.txt

# 1. Ejecutar verificación formal sobre código vulnerable generado por IA
PYTHONPATH=src python -m axioma.cli examples/buggy_ai_code.py

# 2. Exportar certificado CEGIS en JSON para pipelines de auto-reparación con IA
PYTHONPATH=src python -m axioma.cli examples/buggy_ai_code.py --json

# 3. Verificar una implementación corregida matemáticamente
PYTHONPATH=src python -m axioma.cli examples/verified_safe_code.py
```

### Ejemplo de Salida Formal (`examples/buggy_ai_code.py`)
```text
╭────────────────────────────────────────────────────────────────────╮
│ AXIOMA — Neuro-Symbolic Formal Verifier                            │
│ Target: examples/buggy_ai_code.py | Engine: Z3 Theorem Prover      │
╰────────────────────────────────────────────────────────────────────╯
                 Proven Logic & Contract Vulnerabilities
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Function                  ┃ Line ┃ Vulnerability             ┃ Mathematical Counterexample   ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ calculate_risk_ratio      │ 8    │ ZeroDivisionError         │ assets = 101,                 │
│                           │      │ (Proven)                  │ liabilities = 56, buffer = 11 │
│ validate_loan_eligibility │ 15   │ UnreachableBranch         │ status = No valid input       │
│                           │      │ (Proven)                  │ exists                        │
│ apply_discount            │ 24   │ ContractViolation         │ price = 1, coupon = 2         │
│                           │      │ (Proven)                  │                               │
└───────────────────────────┴──────┴───────────────────────────┴───────────────────────────────┘
```

---

## Ejecutar la Suite de Pruebas
```bash
PYTHONPATH=src pytest -v
```
