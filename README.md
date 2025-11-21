# guiafiepb

Web scraper para o Guia Industrial da FIEPB - extrai dados de empresas do portal https://guiaindustrial.fiepb.com.br

## Instalação

### Para desenvolvimento

Clone o repositório e instale em modo editável:

```bash
git clone https://github.com/yourusername/guiafiepb.git
cd guiafiepb
pip install -e .
```

### Para usuários

Instale diretamente do repositório:

```bash
pip install git+https://github.com/yourusername/guiafiepb.git
```

## Uso

### Linha de comando

O pacote fornece um comando CLI que aceita uma lista de IDs de empresas ou busca automaticamente todos os IDs:

```bash
# Buscar TODAS as empresas automaticamente
guiafiepb --all

# Buscar todas a partir de um ID específico
guiafiepb --all --start-id 100

# Ajustar quantos IDs consecutivos não encontrados antes de parar (default: 20)
guiafiepb --all --max-missing 50

# Salvar IDs não encontrados em arquivo separado
guiafiepb --ids 1-100 --show-missing
# Isso cria um arquivo empresa_fiepb_missing.txt com os IDs não encontrados

# Buscar todas e rastrear IDs não encontrados
guiafiepb --all --show-missing

# Buscar empresas com IDs específicos
guiafiepb --ids 1,2,3,4,5

# Buscar um intervalo de IDs
guiafiepb --ids 1-100

# Buscar usando mix de IDs e intervalos
guiafiepb --ids 1,2,5-10,15,20-25

# Ler IDs de um arquivo
guiafiepb --file ids.txt

# Especificar formato de saída (csv, json, ou both)
guiafiepb --ids 1-10 --format json --output empresas

# Salvar em ambos os formatos
guiafiepb --ids 1-50 --format both --output dados_empresas

# Ajustar delay entre requisições (para ser mais gentil com o servidor)
guiafiepb --ids 1-100 --delay 2.0
```

### Formato do arquivo de IDs

O arquivo pode conter IDs em diferentes formatos:

```
# Um ID por linha
1
2
3
4
5
```

Ou separados por vírgula:

```
1,2,3,4,5
```

### Como módulo Python

Você também pode usar o pacote diretamente no seu código Python:

```python
from guiafiepb.scraper import FIEPBScraper
from guiafiepb.exporter import export_to_csv, export_to_json

# Criar scraper
scraper = FIEPBScraper(delay=1.0)

# Buscar empresas
ids = [1, 2, 3, 4, 5]
companies = scraper.fetch_multiple(ids)

# Exportar dados
export_to_csv(companies, "empresas.csv")
export_to_json(companies, "empresas.json")
```

## Dados extraídos

O scraper extrai as seguintes informações de cada empresa:

- ID
- Nome da empresa (razão social)
- Nome fantasia (quando disponível, em coluna separada)
- CNPJ (formatado automaticamente: nn.nnn.nnn/nnnn-nn)
- Inscrição estadual
- Porte da empresa
- CNAE código (ex: 4120-4/00)
- CNAE descrição (ex: Construção de edifícios)
- Atividade principal
- Endereço completo
- Cidade
- Estado
- CEP
- Telefone
- Email (decodificado automaticamente da proteção Cloudflare)
- Produtos/Serviços
- Status de exportação
- Reciclagem de resíduos
- URL da página

## Desenvolvimento

Para contribuir com este projeto:

1. Clone o repositório
2. Instale em modo editável: `pip install -e .`
3. Faça suas alterações
4. Teste suas alterações

## Observações importantes

- O scraper inclui um delay padrão de 1 segundo entre requisições para não sobrecarregar o servidor
- IDs inexistentes são ignorados automaticamente
- Os dados são salvos com encoding UTF-8 para suportar acentos e caracteres especiais

## Licença

Adicione sua licença aqui.
