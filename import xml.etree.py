import xml.etree.ElementTree as ET
from reportlab.lib.pagesizes import letter # type: ignore
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer # type: ignore
from reportlab.lib.styles import getSampleStyleSheet # type: ignore
from datetime import datetime
import os



# ---Configuaration ----
#Remplacer ceci par le chemin de votre fichier pacs.008
INPUT_XML_FILE ='exemple_pacs008.xml'
OUT_PDF_FILE = 'Rapport_pacs008.pdf'
NA_VALUE = 'N/A'
XML_NAMESPACE = {'pacs':'urn:iso:std:20022:tech:xsd:pacs.008.001.08'}
# Utilisez la bonne version du namespace si necessaire (ex: pacs.008.001.08, etc.)


def extract_text(element, xpath, namespace, attr=None):
    """
    Extrait le texte d'une balise XPath donnee.
    Affiche "N/A si la balise est absente ou vide apres nettoyage.
    """

    try:
        # Chercher l'element
        found_element = element.find(xpath, namespace)

        if found_element is not None:
            if attr is not None:
                # Extraction de l'attribut (ex:Ccy)
                attr_content = found_element.get(attr)
                return attr_content if attr_content and attr_content.strip() else NA_VALUE


             # Extraction de texte
            if found_element.text is not None:
                text_content = found_element.text.strip()
                return text_content if text_content else NA_VALUE

        return NA_VALUE
    except Exception as e:
        print(f"Erreur d'extraction pour XPath {xpath}{{attr}}:{e}")
        return NA_VALUE
    


        
def read_pacs008(xml_file_path):
    """
    Analyse le fichier pas.008 et extrait les informations cles.
    Gere les erreurs d'analyse XML

    """
    try:
        # 1. Analyse du fichier XML
        tree = ET.parse(xml_file_path)
        root = tree.getroot()

        document = root.find('pacs:Document', XML_NAMESPACE)
        if document is None:
            raise ValueError("Balise <Document> non trouvee. Verifiez le namespace XML")
        
        credit_transfert = document.find('pacs:FIToFICstmrCdtTrf', XML_NAMESPACE)
        if credit_transfert is None:
            raise ValueError("Balise <FIToFICstmrCdtTrf> non trouvee.")
        
        group_header = credit_transfert.find('pacs:GrpHdr', XML_NAMESPACE)
        transacton_info  = credit_transfert.find('pacs:CdtTrfTxInf', XML_NAMESPACE)

        if group_header is None or transacton_info is None:
            raise ValueError("Balise <GrpHdr> ou <CdtTrfTxInf> non trouvees.")
        

        # ---- Extraction des donnees ----

        #Recuperation du montant et de la devise
        instd_amt = extract_text(transacton_info, 'pacs:InstdAmt', XML_NAMESPACE)
        instd_ccy = extract_text(transacton_info, 'pacs:InstdAmt', atrr='Ccy')

        # Les donnees Extraites

        data = {
            #1. En-tete de Groupe
            "Identifiant Message(MsgId)":extract_text(group_header, 'pacs:MsgId', XML_NAMESPACE),
            "Date Creation(creDtTm)":extract_text(group_header, 'pacs:CreDtTm', XML_NAMESPACE),
            "Montant Total(TtlIntBkSttlmAmt)":extract_text(group_header, 'pacs:TtlIntBkSttlmAmt', XML_NAMESPACE)+" "+extract_text(group_header, 'pacs:TtlIntBkSttlmAmt', XML_NAMESPACE, attr='Ccy'),


            #2. Institutions Financiere (Agents)
            "Agent Debiteur BIC(DbtrAgt)":extract_text(transacton_info, 'pacs:DbtrAgt/pacs:FinInstnld/pacs:BICFI', XML_NAMESPACE),
            "Agent Crediteur BIC(CdtrAgt)":extract_text(transacton_info, 'pacs:CdtrAgt/pacs:FinInstnld/pacs:BICFI', XML_NAMESPACE),
            "Agent Instructeur BIC(InstgAgt)":extract_text(transacton_info, 'pacs:InstgAgt/pacs:FinInstnld/pacs:BICFI', XML_NAMESPACE),
            "Agent Instruit BIC(InstdAgt)":extract_text(transacton_info, 'pacs:InstdAgt/pacs:FinInstnld/pacs:BICFI', XML_NAMESPACE),
            "Agent Intermediaire 1 BIC(IntrmyAgt1)":extract_text(transacton_info, 'pacs:IntrmyAgt1/pacs:FinInstnld/pacs:BICFI', XML_NAMESPACE),


            #3. Informations sur le paiement
            "Identifiant End-to-End(EndToEndId)":extract_text(transacton_info, 'pacs:PmtId/pacs:EndToEndId', XML_NAMESPACE),
            "Montant Ordonne":f"{instd_amt}{instd_ccy}",
            "Type de frais(ChrgBr)":extract_text(transacton_info,'pacs:ChrgBr', XML_NAMESPACE),
            

            #4. Debiteur (Partie Payante)
            "Nom Debiteur(DbtrNm)":extract_text(transacton_info, 'pacs:Dbtr/pacs:Mn', XML_NAMESPACE),
            "IBAN Debiteur(DbtrAcctId)":extract_text(transacton_info, 'pacs:DbtrAcct/pacs:Id/pacs:Othr/pacs:Id', XML_NAMESPACE),

            #5. Crediteur (Beneficiaire)
            "Nom Crediteur(CdtrNm)":extract_text(transacton_info,'pacs:Cdtr/pacs:Nm', XML_NAMESPACE),
            "Adresse Crediteur(CdtrAdr)":f"{extract_text(transacton_info,'pacs:Cdtr/pacs:PstlAdr/pacs:StrNm', XML_NAMESPACE)},{extract_text(transacton_info,'pacs:Cdtr/pacs:PstlAdr/pacs:PstCd',XML_NAMESPACE)},{extract_text(transacton_info,'pacs:Cdtr/pacs:PstlAdr/pacs:TwnNm', XML_NAMESPACE)},{extract_text(transacton_info,'pacs:Cdtr/pacs:PstlAdr/pacs:Ctry', XML_NAMESPACE)}",
            "IBAN Crediteur(CdtrAcctIBAN)":extract_text(transacton_info,'pacs:CdtrAcct/pacs:Id/pacs:Othr/pacs:Id', XML_NAMESPACE),


            #6. Remittance information
            "Remittance information(Ustrd)":extract_text(transacton_info,'pacs:RmtInf/pacs:Ustrd', XML_NAMESPACE)
        }


        # Nettoyage de l'adresse si elle est completement 'N/A'
        na_adr_pattern = f"{NA_VALUE},{NA_VALUE},{NA_VALUE}"
        data['Adresse Crediteur(CdtrAdr)'] = data['Adresse Crediteur(CdtrAdr)'].replace(na_adr_pattern,NA_VALUE)

        return data
    
    except FileNotFoundError:
        print(f"Erreur:Le fichier'{xml_file_path}' est introuvable.")
        return None
    except ET.ParseError as e:
        print(f"Erreur d'analyse XML: Le fichier est mal forme. Details:{e}")
        return None
    except ValueError as e:
        print(f"Erreur de structure pacs.008: {e}")
        return None
    except Exception as e:
        print(f"Une erreur inattendue s'est produite: {e}")
        return None
    

def generate_pdf_report(data, output_pdf_path):
     """
     Generer un rapport pdf a partir des donnees extraites    
     """
     if data is None:
        print("La generation PDF est annulee en raison d'erreurs d'extraction de donnees")
        return
     
     try:
         doc=SimpleDocTemplate(
             output_pdf_path,
             pagesize=letter,
             title="Rapport de Lecture pacs.008"
         )
         styles = getSampleStyleSheet()
         story = []

         #--- Titre du Document ----

         story.append(Paragraph("Rapport de lecture Swift pacs.008**", styles['h1']))
         story.append(Paragraph(f"Fichier:{os.path.basename(INPUT_XML_FILE)}|Généré le: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",styles['Normal']))
         story.append(Spacer(1,12))
         story.append(Paragraph("-"*80, styles['Normal']))
         story.append(Spacer(1,12))

         #--- Affichage des donnees ----


         #Definition de la sequence des sections
         sections_order = {
             "Identifiant Message":"En-tete du Message",
             "Agent Debiteur BIC":"Chaine des Institutions Financieres",
             "Identifiant End-To-End":"Details du paiement",
             "Nom du Debiteur":"Information Debiteur",
             "Nom Crediteur":"Information Crediteur",
             "Remittance Information Non structuree":"Remittance Information"
         }

         current_section = ""

         for key, value in data.items():
             #determiner la section pour les titres
             start_key = key.split(' ')[0]

             if start_key in sections_order:
                 new_section = sections_order[start_key]
                 if new_section != current_section:
                     #saut de ligne et de titres de section
                     story.append(Spacer(1,12))
                     story.append(Paragraph(f"##{new_section}", styles['h2']))
                     story.append(Spacer(1,6))
                     current_section=new_section

                # Formatage de la ligne de donnees
                # Mettre en evidence les Agents
                 if current_section == "Chaine des Institutions Financieres":
                     line = f"**{key}:**{value}"
                     story.append(Paragraph(line,styles['AgentName']))
                 else:
                     line=f"**{key}:**{value}"
                     story.append(Paragraph(line, styles['Normal']))

                # Ajouter un espace apres certaines cles pour la lisibilite
                 if "IBAN" in key or "Montant" in key or "TtlIntrBkSttlnAmt" in key or "BIC" in key:
                     story.append(Spacer(1,3))


            # Construction du PDF
             doc.build(story)
             print(f"Rapport PDF genere avec succes: {output_pdf_path}")
             print(f"Les balises vides ou manquantes affichent: **{NA_VALUE}**")

     except Exception as e:
         print(f"Erreur lors de la generation du PDF avec reportlab: {e}")


# ---- Point d'entree Principale
if __name__ == '__main__':
    #Creation de Message Swift pour Test
    if not os.path.exists(INPUT_XML_FILE):
        print(f"Creation de fichier XML d'exemple ({INPUT_XML_FILE}) pour le test.")
        
        example_xml_content = f"""<?xml version="1.0" ?>
<!--
THE MESSAGE WILL WORK AS IS IN THE READINESS PORTAL. IT IS ESSENTIAL THAT USERS REMOVE THE ENVELOPE AND REPLACE IT WITH THEIR OWN TRANSPORT HEADER (FOR EXAMPLE FOR ALLIANCE ACCESS YOU WOULD USE THE XML V2 HEADERS).
=========================================================================================================================================================================================
SWIFT © 2020. All rights reserved.
This publication contains SWIFT or third-party confidential information. Do not disclose this publication outside your organisation without SWIFTs prior written consent.
The use of this document is governed by the legal notices appearing at the end of this document. By using this document, you will be deemed to have accepted those legal notices.
====================================================================================================================================================================
p.8.1.2Agent A RBS sends a pacs.008 to Agent B DNB
========================================================================================================================
-->
<Envelope xmlns="urn:swift:xsd:envelope" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <head:AppHdr xmlns:head="urn:iso:std:iso:20022:tech:xsd:head.001.001.02">
    <head:Fr>
      <head:FIId>
        <head:FinInstnId>
          <head:BICFI>RBOSGB2L</head:BICFI>
        </head:FinInstnId>
      </head:FIId>
    </head:Fr>
    <head:To>
      <head:FIId>
        <head:FinInstnId>
          <head:BICFI>DNBANOKK</head:BICFI>
        </head:FinInstnId>
      </head:FIId>
    </head:To>
    <head:BizMsgIdr>pacs8bizmsgidr01</head:BizMsgIdr>
    <head:MsgDefIdr>pacs.008.001.08</head:MsgDefIdr>
    <head:BizSvc>swift.cbprplus.03</head:BizSvc>
    <head:CreDt>2021-06-03T12:54:41+01:00</head:CreDt>
  </head:AppHdr>
  <pacs:Document xmlns:pacs="urn:iso:std:iso:20022:tech:xsd:pacs.008.001.08">
    <pacs:FIToFICstmrCdtTrf>
      <pacs:GrpHdr>
        <pacs:MsgId>pacs8bizmsgidr01</pacs:MsgId>
        <pacs:CreDtTm>2021-06-03T12:54:41+01:00</pacs:CreDtTm>
        <pacs:NbOfTxs>1</pacs:NbOfTxs>
        <pacs:SttlmInf>
          <pacs:SttlmMtd>INDA</pacs:SttlmMtd>
        </pacs:SttlmInf>
      </pacs:GrpHdr>
      <pacs:CdtTrfTxInf>
        <pacs:PmtId>
          <pacs:InstrId>pacs8bizmsgidr01</pacs:InstrId>
          <pacs:EndToEndId>E2E04044506271305</pacs:EndToEndId>
          <pacs:UETR>174c245f-2682-4291-ad67-2a41e530cd27</pacs:UETR>
        </pacs:PmtId>
        <pacs:IntrBkSttlmAmt Ccy="NOK">2365000</pacs:IntrBkSttlmAmt>
        <pacs:IntrBkSttlmDt>2021-06-03</pacs:IntrBkSttlmDt>
        <pacs:InstdAmt Ccy="NOK">2365000</pacs:InstdAmt>
        <pacs:ChrgBr>DEBT</pacs:ChrgBr>
        <pacs:InstgAgt>
          <pacs:FinInstnId>
            <pacs:BICFI>RBOSGB2L</pacs:BICFI>
          </pacs:FinInstnId>
        </pacs:InstgAgt>
        <pacs:InstdAgt>
          <pacs:FinInstnId>
            <pacs:BICFI>DNBANOKK</pacs:BICFI>
          </pacs:FinInstnId>
        </pacs:InstdAgt>
        <pacs:InitgPty>
          <pacs:Id>
            <pacs:OrgId>
              <pacs:AnyBIC>HBUKGB4B</pacs:AnyBIC>
            </pacs:OrgId>
          </pacs:Id>
        </pacs:InitgPty>
        <pacs:Dbtr>
          <pacs:Nm>ICAP</pacs:Nm>
          <pacs:PstlAdr>
            <pacs:StrtNm>Bishopsgate</pacs:StrtNm>
            <pacs:TwnNm>London</pacs:TwnNm>
            <pacs:Ctry>GB</pacs:Ctry>
          </pacs:PstlAdr>
        </pacs:Dbtr>
        <pacs:DbtrAcct>
          <pacs:Id>
            <pacs:Othr>
              <pacs:Id>60779465</pacs:Id>
            </pacs:Othr>
          </pacs:Id>
        </pacs:DbtrAcct>
        <pacs:DbtrAgt>
          <pacs:FinInstnId>
            <pacs:BICFI>RBOSGB2L</pacs:BICFI>
          </pacs:FinInstnId>
        </pacs:DbtrAgt>
        <pacs:CdtrAgt>
          <pacs:FinInstnId>
            <pacs:BICFI>DNBANOKK</pacs:BICFI>
          </pacs:FinInstnId>
        </pacs:CdtrAgt>
        <pacs:Cdtr>
          <pacs:Nm>Guardian</pacs:Nm>
          <pacs:PstlAdr>
            <pacs:StrtNm>Drammensveien 106</pacs:StrtNm>
            <pacs:TwnNm>Oslo</pacs:TwnNm>
            <pacs:Ctry>NO</pacs:Ctry>
          </pacs:PstlAdr>
        </pacs:Cdtr>
        <pacs:CdtrAcct>
          <pacs:Id>
            <pacs:Othr>
              <pacs:Id>123654786</pacs:Id>
            </pacs:Othr>
          </pacs:Id>
        </pacs:CdtrAcct>
      </pacs:CdtTrfTxInf>
    </pacs:FIToFICstmrCdtTrf>
  </pacs:Document>
</Envelope>"""
        with open(INPUT_XML_FILE, 'w') as f:
            f.write(example_xml_content)
        print(f"Un fichier XML d'exemple a ete cree pour le test, incluant des agents et des balises manquantes")
        print("-"*50)

        #Executer le processus

        extracted_data = read_pacs008(INPUT_XML_FILE)
        generate_pdf_report(extracted_data, OUT_PDF_FILE)