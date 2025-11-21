"""Web scraper for FIEPB industrial guide."""

import requests
from bs4 import BeautifulSoup
from typing import Dict, Optional
import time


def decode_cloudflare_email(encoded: str) -> str:
    """
    Decode Cloudflare-protected email addresses.

    Cloudflare uses a simple XOR cipher where the first byte is the key.

    Args:
        encoded: Encoded email string from data-cfemail attribute

    Returns:
        Decoded email address
    """
    if not encoded or len(encoded) < 2:
        return ""

    try:
        # First byte is the XOR key
        key = int(encoded[:2], 16)

        # Decode the rest
        decoded = ""
        for i in range(2, len(encoded), 2):
            byte = int(encoded[i:i+2], 16)
            decoded += chr(byte ^ key)

        return decoded
    except (ValueError, IndexError):
        return ""


def format_cnpj(cnpj: str) -> str:
    """
    Format CNPJ to Brazilian standard: nn.nnn.nnn/nnnn-nn

    Args:
        cnpj: Raw CNPJ string (14 digits)

    Returns:
        Formatted CNPJ string
    """
    if not cnpj:
        return ""

    # Remove any existing formatting
    cnpj_clean = "".join(filter(str.isdigit, cnpj))

    # Check if we have exactly 14 digits
    if len(cnpj_clean) != 14:
        return cnpj  # Return original if not valid

    # Format: nn.nnn.nnn/nnnn-nn
    formatted = f"{cnpj_clean[:2]}.{cnpj_clean[2:5]}.{cnpj_clean[5:8]}/{cnpj_clean[8:12]}-{cnpj_clean[12:14]}"
    return formatted


class FIEPBScraper:
    """Scraper for FIEPB industrial guide companies."""

    BASE_URL = "https://guiaindustrial.fiepb.com.br/empresas/view/id/"

    def __init__(self, delay: float = 1.0):
        """
        Initialize the scraper.

        Args:
            delay: Delay in seconds between requests (default: 1.0)
        """
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })

    def fetch_company(self, company_id: int) -> Optional[Dict[str, str]]:
        """
        Fetch company data by ID.

        Args:
            company_id: The company ID to fetch

        Returns:
            Dictionary with company data or None if not found
        """
        url = f"{self.BASE_URL}{company_id}"

        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()

            if "empresa não encontrada" in response.text.lower() or response.status_code == 404:
                return None

            company_data = self._parse_company_page(response.text, company_id)

            # Consider company as not found if name is empty
            if not company_data.get("nome"):
                return None

            return company_data

        except requests.RequestException as e:
            print(f"Erro ao buscar empresa ID {company_id}: {e}")
            return None

        finally:
            time.sleep(self.delay)

    def _parse_company_page(self, html: str, company_id: int) -> Dict[str, str]:
        """
        Parse company information from HTML.

        Args:
            html: HTML content of the page
            company_id: The company ID

        Returns:
            Dictionary with extracted company data
        """
        soup = BeautifulSoup(html, "lxml")

        data = {
            "id": str(company_id),
            "nome": "",
            "nome_fantasia": "",
            "cnpj": "",
            "inscricao_estadual": "",
            "porte": "",
            "cnae_codigo": "",
            "cnae_descricao": "",
            "atividade_principal": "",
            "endereco": "",
            "cidade": "",
            "estado": "",
            "cep": "",
            "telefone": "",
            "email": "",
            "produtos_servicos": "",
            "exporta": "",
            "recicla_residuos": "",
        }

        # Extract company name and nome fantasia from h3 tag in panel-heading
        panel_heading = soup.find("div", class_="panel-heading")
        if panel_heading:
            h3 = panel_heading.find("h3")
            if h3:
                # Get the full text and split by newlines/br tags
                h3_text = h3.get_text(separator="|", strip=True)

                # Check if there's a nome fantasia
                if "Nome Fantasia:" in h3_text:
                    parts = h3_text.split("|")
                    data["nome"] = parts[0].strip()
                    # Extract nome fantasia from the second part
                    for part in parts[1:]:
                        if "Nome Fantasia:" in part:
                            data["nome_fantasia"] = part.replace("Nome Fantasia:", "").strip()
                            break
                else:
                    data["nome"] = h3_text.strip()

        # Helper function to extract value after a <b> tag
        def get_field_value(label: str) -> str:
            """Extract value that comes after a <b> tag with specific label."""
            b_tags = soup.find_all("b")
            for b in b_tags:
                if label.lower() in b.get_text().lower():
                    # Get parent div and extract text after <br/>
                    parent = b.parent
                    if parent:
                        # Get all text from parent and remove the label
                        full_text = parent.get_text(separator=" ", strip=True)
                        label_text = b.get_text(strip=True)
                        # Remove label and clean
                        value = full_text.replace(label_text, "").strip()
                        return value
            return ""

        # Extract fields using b tags
        cnpj_raw = get_field_value("CNPJ")
        data["cnpj"] = format_cnpj(cnpj_raw)
        data["inscricao_estadual"] = get_field_value("Inscrição Estadual")
        data["porte"] = get_field_value("Porte")

        # Extract and split CNAE code and description
        cnae_full = get_field_value("CNAE")
        if cnae_full and " - " in cnae_full:
            parts = cnae_full.split(" - ", 1)
            data["cnae_codigo"] = parts[0].strip()
            data["cnae_descricao"] = parts[1].strip() if len(parts) > 1 else ""
        else:
            data["cnae_codigo"] = cnae_full

        data["exporta"] = get_field_value("Exporta")
        data["recicla_residuos"] = get_field_value("Comercializa Resíduos")

        # Extract phone numbers - look for Telefone(s) b tag
        phone_value = get_field_value("Telefone")
        if phone_value:
            data["telefone"] = phone_value

        # Extract email - it's protected by Cloudflare
        email_b = soup.find("b", string=lambda s: s and "E-mail" in s)
        if email_b:
            parent = email_b.parent
            if parent:
                # Look for Cloudflare-protected email
                cf_email_span = parent.find("span", class_="__cf_email__")
                if cf_email_span and cf_email_span.has_attr("data-cfemail"):
                    encoded_email = cf_email_span["data-cfemail"]
                    data["email"] = decode_cloudflare_email(encoded_email)
                else:
                    # Fallback: try to find plain text email
                    email_text = parent.get_text(strip=True)
                    if "@" in email_text:
                        import re
                        email_match = re.search(r"[\w\.-]+@[\w\.-]+\.\w+", email_text)
                        if email_match:
                            data["email"] = email_match.group(0)

        # Extract address from table with id starting with "endereco-"
        import re
        address_tr = soup.find("tr", id=re.compile(r"^endereco-"))
        if address_tr:
            # Find the paragraph with address
            p_tag = address_tr.find("p")
            if p_tag:
                # Get all text from p tag, but not from small tag (phone)
                full_address = ""
                for content in p_tag.contents:
                    if content.name != "small" and content.name != "br":
                        text = content.strip() if isinstance(content, str) else content.get_text(strip=True)
                        if text:
                            full_address += text + " "

                data["endereco"] = full_address.strip()

                # Extract city, state, and CEP from address
                # Format: RUA NAME - NUMBER, NEIGHBORHOOD - CITY, STATE - CEP
                if " - " in data["endereco"]:
                    # Try to find state (2 letters) and CEP pattern
                    state_match = re.search(r",\s*([A-Z]{2})\s*-", data["endereco"])
                    if state_match:
                        data["estado"] = state_match.group(1)

                    cep_match = re.search(r"-\s*(\d{5}-?\d{3})$", data["endereco"])
                    if cep_match:
                        data["cep"] = cep_match.group(1)

                    # Extract city (between last neighborhood and state)
                    city_match = re.search(r"-\s*([^,]+),\s*[A-Z]{2}\s*-", data["endereco"])
                    if city_match:
                        data["cidade"] = city_match.group(1).strip()

                # Extract phone from small tag
                small_tag = p_tag.find("small")
                if small_tag:
                    phone_text = small_tag.get_text(strip=True)
                    # Remove "Telefone(s):" prefix
                    phone_text = re.sub(r"Telefone\(s\):\s*", "", phone_text, flags=re.IGNORECASE)
                    data["telefone"] = phone_text.strip()

        # Extract product/service information from table
        # Find all tables and look for one with "Produto" header
        tables = soup.find_all("table", class_="table")
        for table in tables:
            # Look for the header with "Produto"
            header_row = table.find("tr", class_="color-7")
            if header_row and "Produto" in header_row.get_text():
                # Get the next data row (color-5)
                data_row = table.find("tr", class_="color-5")
                if data_row:
                    tds = data_row.find_all("td")
                    if len(tds) >= 3:
                        data["produtos_servicos"] = tds[0].get_text(strip=True)
                        # tds[1] has destination (Destino)
                        exporta_td = tds[2]
                        data["exporta"] = exporta_td.get_text(strip=True)
                break

        # Store URL
        data["url"] = f"{self.BASE_URL}{company_id}"

        return data

    def fetch_multiple(self, company_ids: list[int], track_missing: bool = False) -> tuple[list[Dict[str, str]], list[int]]:
        """
        Fetch multiple companies by their IDs.

        Args:
            company_ids: List of company IDs to fetch
            track_missing: If True, return list of missing IDs

        Returns:
            Tuple of (list of company data dictionaries, list of missing IDs)
        """
        companies = []
        missing_ids = []
        total = len(company_ids)

        for idx, company_id in enumerate(company_ids, 1):
            print(f"Buscando empresa {idx}/{total} (ID: {company_id})...")

            company_data = self.fetch_company(company_id)

            if company_data:
                companies.append(company_data)
                print(f"  ✓ Encontrada: {company_data.get('nome', 'N/A')}")
            else:
                if track_missing:
                    missing_ids.append(company_id)
                print(f"  ✗ Empresa não encontrada")

        return companies, missing_ids

    def fetch_all(self, start_id: int = 1, max_consecutive_missing: int = 20, track_missing: bool = False) -> tuple[list[Dict[str, str]], list[int]]:
        """
        Fetch all companies starting from start_id until max_consecutive_missing not found.

        Args:
            start_id: ID to start from (default: 1)
            max_consecutive_missing: Stop after this many consecutive IDs not found (default: 20)
            track_missing: If True, return list of missing IDs

        Returns:
            Tuple of (list of company data dictionaries, list of missing IDs)
        """
        companies = []
        missing_ids = []
        current_id = start_id
        consecutive_missing = 0
        total_found = 0

        print(f"🔍 Buscando todas as empresas a partir do ID {start_id}...")
        print(f"⏱️  Delay entre requisições: {self.delay}s")
        print(f"🛑 Parando após {max_consecutive_missing} IDs consecutivos não encontrados\n")

        while consecutive_missing < max_consecutive_missing:
            print(f"Buscando ID {current_id} (encontradas: {total_found}, consecutivas não encontradas: {consecutive_missing})...")

            company_data = self.fetch_company(current_id)

            if company_data:
                companies.append(company_data)
                total_found += 1
                consecutive_missing = 0  # Reset counter
                print(f"  ✓ Encontrada: {company_data.get('nome', 'N/A')}")
            else:
                consecutive_missing += 1
                if track_missing:
                    missing_ids.append(current_id)
                print(f"  ✗ Empresa não encontrada")

            current_id += 1

        print(f"\n🛑 Parando após {max_consecutive_missing} IDs consecutivos não encontrados")
        print(f"✓ Total de empresas encontradas: {total_found}")
        if track_missing:
            print(f"✗ Total de IDs não encontrados: {len(missing_ids)}")

        return companies, missing_ids
