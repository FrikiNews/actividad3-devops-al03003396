# Actividad 3 – Diseño de Ambientes en AWS con VPC + Administración con Python (boto3)

**Alumno:** Humberto Tijerina Alanis  
**Matrícula:** al03003396  
**Materia:** DevOps

---

## Estructura del proyecto

```
Actividad 3/
├── gestionar_ambientes.py   # Script Python con menú interactivo (boto3)
├── vpc_template.yaml        # Plantilla CloudFormation parametrizada
└── README.md
```

---

## Arquitectura implementada

Se crean **dos stacks CloudFormation independientes** (uno por ambiente), cada uno con:

| Recurso             | Desarrollo             | Producción              |
| ------------------- | ---------------------- | ----------------------- |
| VPC                 | `vpc-dev-al03003396`   | `vpc-prod-al03003396`   |
| CIDR VPC            | `10.0.0.0/16`          | `10.1.0.0/16`           |
| Subred pública      | `10.0.1.0/24`          | `10.1.1.0/24`           |
| Subred privada      | `10.0.2.0/24`          | `10.1.2.0/24`           |
| EC2 admin (pública) | `dev-admin-al03003396` | `prod-admin-al03003396` |
| EC2 app (privada)   | `dev-app-al03003396`   | `prod-app-al03003396`   |

Las dos VPCs son **completamente independientes** y no tienen peering ni conectividad entre sí.

---

## Despliegue con CloudFormation

### Pre-requisitos

- AWS CLI configurado (`aws configure` o credenciales del Learner Lab activas)
- Par de claves SSH creado en la misma región
- Región: `us-east-1`

### Desplegar ambiente Desarrollo

```bash
aws cloudformation create-stack \
  --stack-name vpc-dev-al03003396 \
  --template-body file://vpc_template.yaml \
  --parameters \
      ParameterKey=Environment,ParameterValue=dev \
      ParameterKey=Matricula,ParameterValue=al03003396 \
      ParameterKey=KeyName,ParameterValue=<nombre-de-tu-key> \
  --capabilities CAPABILITY_NAMED_IAM \
  --region us-east-1
```

### Desplegar ambiente Producción

```bash
aws cloudformation create-stack \
  --stack-name vpc-prod-al03003396 \
  --template-body file://vpc_template.yaml \
  --parameters \
      ParameterKey=Environment,ParameterValue=prod \
      ParameterKey=Matricula,ParameterValue=al03003396 \
      ParameterKey=KeyName,ParameterValue=<nombre-de-tu-key> \
  --capabilities CAPABILITY_NAMED_IAM \
  --region us-east-1
```

### Consultar outputs (IPs) al terminar el despliegue

```bash
aws cloudformation describe-stacks \
  --stack-name vpc-dev-al03003396 \
  --query "Stacks[0].Outputs" \
  --output table
```

---

## Acceso SSH a las instancias

### 1. Conectar a la EC2 de administración (pública)

```bash
ssh -i <tu-key>.pem ec2-user@<IP-PUBLICA-ADMIN>
```

### 2. Desde la EC2 admin, conectar a la EC2 de servicio (privada)

La clave SSH debe estar presente en la EC2 admin para hacer el salto:

```bash
# Copiar la clave hacia la EC2 admin (desde tu máquina local)
scp -i <tu-key>.pem <tu-key>.pem ec2-user@<IP-PUBLICA-ADMIN>:~/

# Conectar a la privada desde la admin
ssh -i <tu-key>.pem ec2-user@<IP-PRIVADA-APP>
```

---

## Script de administración (gestionar_ambientes.py)

### Instalación de dependencias

El UserData de la plantilla instala boto3 automáticamente. Si necesitas instalarlo de forma manual:

```bash
pip3 install boto3
```

### Ejecución

```bash
# Elegir ambiente interactivamente
python3 gestionar_ambientes.py

# Abrir directamente el ambiente Desarrollo
python3 gestionar_ambientes.py dev

# Abrir directamente el ambiente Producción
python3 gestionar_ambientes.py prod
```

### Ejemplo de pantalla

```
================================================
  Alumno:    Humberto Tijerina Alanis
  Matrícula: al03003396
  Ambiente:  Desarrollo
================================================
  1. Listar instancias
  2. Iniciar instancia
  3. Detener instancia
  4. Reiniciar instancia
  5. Salir
================================================
  Seleccione una opción:
```

### Filtros de boto3 utilizados

Las instancias se filtran con dos tags para mostrar solo las del ambiente correcto:

```python
filtros = [
    {"Name": "tag:Environment", "Values": ["Development"]},  # o "Production"
    {"Name": "tag:Owner",       "Values": ["al03003396"]},
]
```

---

## Tags obligatorios en todos los recursos

| Tag           | Valor (dev)          | Valor (prod)          |
| ------------- | -------------------- | --------------------- |
| `Name`        | `vpc-dev-al03003396` | `vpc-prod-al03003396` |
| `Environment` | `Development`        | `Production`          |
| `Owner`       | `al03003396`         | `al03003396`          |

---

## Seguridad implementada

| Regla               | Descripción                                                                        |
| ------------------- | ---------------------------------------------------------------------------------- |
| `sg-admin-*`        | Permite SSH (puerto 22) desde `0.0.0.0/0` hacia la EC2 pública                     |
| `sg-app-*`          | Permite SSH (puerto 22) **solo** desde `sg-admin-*` (referencia por SG, no por IP) |
| EC2 privada         | `MapPublicIpOnLaunch: false` → nunca recibe IP pública                             |
| Subred privada      | Tabla de rutas sin salida a Internet                                               |
| VPCs independientes | Sin VPC Peering ni rutas compartidas → aislamiento total                           |

---

## Limpieza de recursos

```bash
aws cloudformation delete-stack --stack-name vpc-dev-al03003396
aws cloudformation delete-stack --stack-name vpc-prod-al03003396
```
