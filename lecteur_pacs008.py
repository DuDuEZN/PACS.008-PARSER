import xml.etree.ElementTree as ET
from reportlab.lib.pagesizes import letter # type: ignore
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer # type: ignore
from reportlab.lib.styles import getSampleStyleSheet # type: ignore
from datetime import datetime
import os

# --- Configuration ----
# Remplacer ceci par le chemin de votre fichier pacs.008
INPUT_XML_FILE = 'exemple_pacs008.xml'
OUT_PDF_FILE = 'Rapport_pacs008.pdf'
NA_VALUE = 'N/A'
XML_NAMESPACE = {'pacs': 'urn:iso:std:iso:20022:tech:xsd:pacs.008.001.08'}

def extract_text(element, xpath, namespace, attr=None):
    """
    Extrait le texte d'une balise XPath donnée.
    Affiche "N/A" si la balise est absente ou vide après nettoyage.
    """
    try:
        # Chercher l'élément
        found_element = element.find(xpath, namespace)

        if found_element is not None:
            if attr is not None:
                # Extraction de l'attribut (ex: Ccy)
                attr_content = found_element.get(attr)
                return attr_content if attr_content and attr_content.strip() else NA_VALUE

            # Extraction de texte
            if found_element.text is not None:
                text_content = found_element.text.strip()
                return text_content if text_content else NA_VALUE

        return NA_VALUE
    except Exception as e:
        print(f"Erreur d'extraction pour XPath {xpath} (attr={attr}): {e}")
        return NA_VALUE

def read_pacs008(xml_file_path):
    """
    Analyse le fichier pacs.008 et extrait les informations clés.
    Gère les erreurs d'analyse XML
    """
    try:
        # 1. Analyse du fichier XML
        tree = ET.parse(xml_file_path)
        root = tree.getroot()

        document = root.find('pacs:Document', XML_NAMESPACE)
        if document is None:
            raise ValueError("Balise <Document> non trouvée. Vérifiez le namespace XML")
        
        credit_transfert = document.find('pacs:FIToFICstmrCdtTrf', XML_NAMESPACE)
        if credit_transfert is None:
            raise ValueError("Balise <FIToFICstmrCdtTrf> non trouvée.")
        
        group_header = credit_transfert.find('pacs:GrpHdr', XML_NAMESPACE)
        transaction_info = credit_transfert.find('pacs:CdtTrfTxInf', XML_NAMESPACE)

        if group_header is None or transaction_info is None:
            raise ValueError("Balise <GrpHdr> ou <CdtTrfTxInf> non trouvées.")

        # ---- Extraction des données ----
        # Récupération du montant et de la devise
        instd_amt = extract_text(transaction_info, 'pacs:InstdAmt', XML_NAMESPACE)
        instd_ccy = extract_text(transaction_info, 'pacs:InstdAmt', XML_NAMESPACE, attr='Ccy')

        # Les données extraites
        data = {
            # 1. En-tête de Groupe
            "Identifiant Message (MsgId)": extract_text(group_header, 'pacs:MsgId', XML_NAMESPACE),
            "Date Creation (CreDtTm)": extract_text(group_header, 'pacs:CreDtTm', XML_NAMESPACE),
            "Montant Total (TtlIntrBkSttlmAmt)": extract_text(group_header, 'pacs:TtlIntrBkSttlmAmt', XML_NAMESPACE) + " " + extract_text(group_header, 'pacs:TtlIntrBkSttlmAmt', XML_NAMESPACE, attr='Ccy'),

            # 2. Institutions Financières (Agents)
            "Agent Debiteur BIC (DbtrAgt)": extract_text(transaction_info, 'pacs:DbtrAgt/pacs:FinInstnId/pacs:BICFI', XML_NAMESPACE),
            "Agent Crediteur BIC (CdtrAgt)": extract_text(transaction_info, 'pacs:CdtrAgt/pacs:FinInstnId/pacs:BICFI', XML_NAMESPACE),
            "Agent Instructeur BIC (InstgAgt)": extract_text(transaction_info, 'pacs:InstgAgt/pacs:FinInstnId/pacs:BICFI', XML_NAMESPACE),
            "Agent Instruit BIC (InstdAgt)": extract_text(transaction_info, 'pacs:InstdAgt/pacs:FinInstnId/pacs:BICFI', XML_NAMESPACE),
            "Agent Intermediaire 1 BIC (IntrmyAgt1)": extract_text(transaction_info, 'pacs:IntrmyAgt1/pacs:FinInstnId/pacs:BICFI', XML_NAMESPACE),

            # 3. Informations sur le paiement
            "Identifiant End-to-End (EndToEndId)": extract_text(transaction_info, 'pacs:PmtId/pacs:EndToEndId', XML_NAMESPACE),
            "Montant Ordonne": f"{instd_amt} {instd_ccy}",
            "Type de frais (ChrgBr)": extract_text(transaction_info, 'pacs:ChrgBr', XML_NAMESPACE),

            # 4. Débiteur (Partie Payante)
            "Nom Debiteur (DbtrNm)": extract_text(transaction_info, 'pacs:Dbtr/pacs:Nm', XML_NAMESPACE),
            "IBAN Debiteur (DbtrAcctId)": extract_text(transaction_info, 'pacs:DbtrAcct/pacs:Id/pacs:Othr/pacs:Id', XML_NAMESPACE),

            # 5. Créditeur (Bénéficiaire)
            "Nom Crediteur (CdtrNm)": extract_text(transaction_info, 'pacs:Cdtr/pacs:Nm', XML_NAMESPACE),
            "Adresse Crediteur (CdtrAdr)": f"{extract_text(transaction_info, 'pacs:Cdtr/pacs:PstlAdr/pacs:StrtNm', XML_NAMESPACE)}, {extract_text(transaction_info, 'pacs:Cdtr/pacs:PstlAdr/pacs:PstCd', XML_NAMESPACE)}, {extract_text(transaction_info, 'pacs:Cdtr/pacs:PstlAdr/pacs:TwnNm', XML_NAMESPACE)}, {extract_text(transaction_info, 'pacs:Cdtr/pacs:PstlAdr/pacs:Ctry', XML_NAMESPACE)}",
            "IBAN Crediteur (CdtrAcctIBAN)": extract_text(transaction_info, 'pacs:CdtrAcct/pacs:Id/pacs:Othr/pacs:Id', XML_NAMESPACE),

            # 6. Remittance information
            "Remittance Information (Ustrd)": extract_text(transaction_info, 'pacs:RmtInf/pacs:Ustrd', XML_NAMESPACE)
        }

        # Nettoyage de l'adresse si elle est complètement 'N/A'
        na_adr_pattern = f"{NA_VALUE}, {NA_VALUE}, {NA_VALUE}, {NA_VALUE}"
        if na_adr_pattern in data['Adresse Crediteur (CdtrAdr)']:
            data['Adresse Crediteur (CdtrAdr)'] = NA_VALUE

        return data
    
    except FileNotFoundError:
        print(f"Erreur: Le fichier '{xml_file_path}' est introuvable.")
        return None
    except ET.ParseError as e:
        print(f"Erreur d'analyse XML: Le fichier est mal formé. Détails: {e}")
        return None
    except ValueError as e:
        print(f"Erreur de structure pacs.008: {e}")
        return None
    except Exception as e:
        print(f"Une erreur inattendue s'est produite: {e}")
        return None

def generate_pdf_report(data, output_pdf_path):
    """
    Générer un rapport PDF à partir des données extraites    
    """
    if data is None:
        print("La génération PDF est annulée en raison d'erreurs d'extraction de données")
        return
    
    try:
        doc = SimpleDocTemplate(
            output_pdf_path,
            pagesize=letter,
            title="Rapport de Lecture pacs.008"
        )
        styles = getSampleStyleSheet()
        story = []

        # --- Titre du Document ----
        story.append(Paragraph("<b>Rapport de lecture Swift pacs.008</b>", styles['Heading1']))
        story.append(Paragraph(f"Fichier: {os.path.basename(INPUT_XML_FILE)} | Généré le: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
        story.append(Spacer(1, 12))
        story.append(Paragraph("-" * 80, styles['Normal']))
        story.append(Spacer(1, 12))

        # --- Affichage des données ----
        # Définition de la séquence des sections
        sections_order = {
            "Identifiant": "En-tête du Message",
            "Agent": "Chaîne des Institutions Financières",
            "Montant": "Détails du paiement",
            "Nom Debiteur": "Information Débiteur",
            "Nom Crediteur": "Information Créditeur",
            "Remittance": "Remittance Information"
        }

        current_section = ""

        for key, value in data.items():
            # Déterminer la section pour les titres
            new_section = ""
            for keyword, section_name in sections_order.items():
                if keyword in key:
                    new_section = section_name
                    break

            if new_section and new_section != current_section:
                # Saut de ligne et titres de section
                story.append(Spacer(1, 12))
                story.append(Paragraph(f"<b>{new_section}</b>", styles['Heading2']))
                story.append(Spacer(1, 6))
                current_section = new_section

            # Formatage de la ligne de données
            line = f"<b>{key}:</b> {value}"
            story.append(Paragraph(line, styles['Normal']))

            # Ajouter un espace après certaines clés pour la lisibilité
            if "IBAN" in key or "Montant" in key or "BIC" in key:
                story.append(Spacer(1, 3))

        # Construction du PDF
        doc.build(story)
        print(f">> Rapport PDF genere avec succes: {output_pdf_path}")
        print(f"Les balises vides ou manquantes affichent: '{NA_VALUE}'")

    except Exception as e:
        print(f"Erreur lors de la génération du PDF avec reportlab: {e}")

# ---- Point d'entrée Principal
if __name__ == '__main__':
    # Création de Message Swift pour Test
    # Vérifier si le fichier existe ET s'il n'est pas vide
    create_example = False
    if not os.path.exists(INPUT_XML_FILE):
        print(f"ERREUR: Le fichier {INPUT_XML_FILE} n'existe pas.")
        print(f"Veuillez placer vos fichiers pacs.008 dans le dossier: {os.path.dirname(INPUT_XML_FILE) or 'courant'}")
        exit(1)

    # Executer le processus
    print(">> Lecteur du fichier XML...")
    extracted_data = read_pacs008(INPUT_XML_FILE)

    if extracted_data:
      print(">> Generation du rapport PDF...")
      generate_pdf_report(extracted_data, OUT_PDF_FILE)
    else:
        print(">> Echec de l'extraction des donnees")
        exit(1) 