# Separador PDF HTNE - Padrão RPS (3.RPS.NF)

Aplicação Desktop desenvolvida em Python para automatizar a leitura, extração, separação por página e renomeação de Notas Fiscais de Serviço Eletrônicas (DANFSe v2.0 / NFS-e Nacional).

## 🚀 Funcionalidades
- **Separação Automática**: Divide PDFs com múltiplas notas em arquivos PDF individuais (1 página por arquivo).
- **Extração de RPS e Nota Fiscal**: Extrai o número do **RPS** (6 dígitos, via campo `RPS:` / `NÚMERO DA DPS`) e o número da **Nota Fiscal** (13 dígitos, via `NÚMERO DA NFS-E` com fallback na Chave de Acesso de 50 dígitos).
- **Renomeação Padronizada**: Salva cada página exatamente no formato `3.<RPS>.<NOTA_FISCAL>.pdf` (ex: `3.240354.2600000239244.pdf`).
- **Interface Gráfica & Drag & Drop**: Mantém o visual e fluxo do projeto original com CustomTkinter + TkinterDnD2.

## 🛠️ Tecnologias Utilizadas
- **Python 3.12**
- **CustomTkinter**: Interface gráfica moderna.
- **PyMuPDF (`pymupdf`)**: Separação de páginas e extração de texto.
- **pdfplumber**: Motor complementar de extração de texto (fallback).
- **TkinterDnD2**: Suporte a Drag & Drop.

## 📦 Como rodar
1. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```
2. Execute a aplicação:
   ```bash
   python main.py
   ```

## 🧪 Como rodar os testes
```bash
python -m unittest discover -s tests -v
```

## 🔨 Gerar Executável
Utilize o arquivo `.spec` ou execute o PyInstaller:
```bash
python -m PyInstaller Separador_PDF_HTNE_RPS.spec
```
