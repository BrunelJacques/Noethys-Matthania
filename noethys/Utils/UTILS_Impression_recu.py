#!/usr/bin/env python
# -*- coding: utf-8 -*-
#------------------------------------------------------------------------
# Application :    Noethys, gestion multi-activités
# Site internet :  www.noethys.com
# Auteur:          Ivan LUCAS
# Copyright:       (c) 2010-11 Ivan LUCAS
# Licence:         Licence GNU GPL
#------------------------------------------------------------------------


from Utils.UTILS_Traduction import _
import os
import FonctionsPerso
from Utils import UTILS_Conversion
from Utils.UTILS_Dates import DateDDEnFr
import wx
from Ctrl import CTRL_Bouton_image

from Dlg import DLG_Noedoc

from Utils import UTILS_Config
SYMBOLE = UTILS_Config.GetParametre("monnaie_symbole", "€")
MONNAIE_SINGULIER = UTILS_Config.GetParametre("monnaie_singulier", "Euro")
MONNAIE_DIVISION = UTILS_Config.GetParametre("monnaie_division", "Centime")

from reportlab.platypus.doctemplate import PageTemplate, BaseDocTemplate, NextPageTemplate
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.platypus.frames import Frame
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

TAILLE_PAGE = A4
LARGEUR_PAGE = TAILLE_PAGE[0]
HAUTEUR_PAGE = TAILLE_PAGE[1]
TAILLE_CADRE_CONTENU = (5*cm, 5*cm, 14*cm, 17*cm)
DICT_VALEURS = {}
COULEUR_FOND = (0.8, 0.8, 1)


def Template(canvas, doc):
    """ Première page de l'attestation """
    doc.modeleDoc.DessineFond(canvas)
    doc.modeleDoc.DessineFormes(canvas)
    doc.modeleDoc.DessineImages(canvas, dictChamps=DICT_VALEURS)
    doc.modeleDoc.DessineTextes(canvas, dictChamps=DICT_VALEURS)


class MyPageTemplate(PageTemplate):
    def __init__(self, id=-1, pageSize=TAILLE_PAGE, doc=None):
        self.pageWidth = pageSize[0]
        self.pageHeight = pageSize[1]

        # Récupère les coordonnées du cadre principal
        cadre_principal = doc.modeleDoc.FindObjet("cadre_principal")
        x, y, l, h = doc.modeleDoc.GetCoordsObjet(cadre_principal)
        global CADRE_CONTENU
        CADRE_CONTENU = (x, y, l, h)
        frame1 = Frame(x, y, l, h, id='F1', leftPadding=0, topPadding=0, rightPadding=0, bottomPadding=0)
        PageTemplate.__init__(self, id, [frame1], Template)

    def afterDrawPage(self, canvas, doc):
        doc.modeleDoc.DessineImages(canvas, dictChamps=DICT_VALEURS)
        doc.modeleDoc.DessineTextes(canvas, dictChamps=DICT_VALEURS)
        doc.modeleDoc.DessineCodesBarres(canvas, dictChamps=DICT_VALEURS)


def creer_styles():
    """ Crée et retourne les styles de paragraphes utilisés dans le document. """
    styleSheet = getSampleStyleSheet()
    styleTexte = styleSheet['BodyText']
    styleTexte.fontName = "Helvetica"
    styleTexte.fontSize = 9
    styleTexte.borderPadding = 9
    styleTexte.leading = 12

    return {
        "h3": styleSheet['Heading3'],
        "texte": styleTexte,
        "intro": ParagraphStyle(
            name="intro",
            fontName="Helvetica",
            fontSize=11,
            leading=14,
            spaceBefore=0,
            spaceAfter=0,
            leftIndent=0,
            rightIndent=0,
            alignment=0,
        ),
        "detail_bold": ParagraphStyle(
            name="detail_bold",
            fontName="Helvetica-Bold",
            fontSize=9,
        ),
        "detail_grille": ParagraphStyle(
            name="detail_grille",
            fontName="Helvetica",
            fontSize=7,
            leading=7,
            spaceBefore=0,
            spaceAfter=0,
        ),
    }


def initialiser_document(IDmodele=None, nomDoc=None):
    """ Initialise le BaseDocTemplate et vérifie la présence du cadre principal. """
    if not nomDoc:
        nomDoc = FonctionsPerso.GenerationNomDoc("RECU_REGLEMENT", "pdf")

    doc = BaseDocTemplate(nomDoc, pagesize=TAILLE_PAGE, showBoundary=False)

    modeleDoc = DLG_Noedoc.ModeleDoc(IDmodele=IDmodele)
    doc.modeleDoc = modeleDoc

    if doc.modeleDoc.FindObjet("cadre_principal") is None:
        raise Exception(
            "Votre modele de document doit obligatoirement comporter un cadre principal. "
            "Retournez dans l'editeur de document et utilisez pour votre modele la commande "
            "'Inserer un objet special > Inserer le cadre principal'."
        )

    doc.addPageTemplates(MyPageTemplate(pageSize=TAILLE_PAGE, doc=doc))
    return doc, nomDoc


def construire_titre(styles, titre=None):
    """ Construit le bloc titre du document. """
    titre_texte = titre if titre is not None else "Reçu de règlement"
    dataTableau = [
        (titre_texte,),
        (u"",),
    ]
    largeursColonnes = [TAILLE_CADRE_CONTENU[2]]
    style = TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONT', (0, 0), (0, 0), "Helvetica-Bold", 19),
        ('FONT', (0, 1), (0, 1), "Helvetica", 8),
        ('LINEBELOW', (0, 0), (0, 0), 0.25, colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
    ])
    tableau = Table(dataTableau, largeursColonnes)
    tableau.setStyle(style)
    return [tableau, Spacer(0, 10)]


def construire_intro(texte_intro, styles, espace_apres=20):
    """ Construit un paragraphe d'introduction italique optionnel. """
    if texte_intro in (None, ""):
        return []
    return [
        Paragraph(u"<i>%s</i>" % texte_intro, styles["intro"]),
        Spacer(0, espace_apres),
    ]


def construire_reglement_unique(dictReglement, styles):
    """ Construit le tableau vertical détaillé pour un seul règlement. """

    dataTableau = []
    largeursColonnes = [120, 280]
    dataTableau.append(("Caractéristiques du règlement", ""))
    paraStyle = styles["detail_bold"]

    montant = dictReglement.get("montant", 0)
    montantEnLettres = UTILS_Conversion.trad(montant, MONNAIE_SINGULIER, MONNAIE_DIVISION).strip()
    montantEnLettres += f" ({dictReglement.get("montantStr", "")})"
    dataTableau.append(("Montant du règlement :", Paragraph(montantEnLettres.capitalize(), paraStyle)))

    mode = dictReglement.get("nomMode")
    if mode not in ("", None):
        dataTableau.append(("Mode de règlement :", Paragraph(str(mode), paraStyle)))

    payeur = dictReglement.get("nomPayeur")
    if payeur not in ("", None):
        dataTableau.append(("Nom du payeur :", Paragraph(str(payeur), paraStyle)))

    emetteur = dictReglement.get("nomEmetteur")
    if emetteur not in ("", None):
        dataTableau.append(("Nom de l'émetteur :", Paragraph(str(emetteur), paraStyle)))

    numPiece = dictReglement.get("numPiece")
    if numPiece not in ("", None):
        dataTableau.append(("Numéro :", Paragraph(str(numPiece), paraStyle)))

    date_reg = dictReglement.get("dateReglement")
    if date_reg:
        if DICT_VALEURS["dateDiffere"]:
            dataTableau.append(("Encaissement différé :", Paragraph(
                "A partir du %s" % DICT_VALEURS["{DATE_DIFFERE}"], paraStyle)))
        else:
            dataTableau.append(("Date du règlement :", Paragraph(
                str(date_reg), paraStyle)))

    style = TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONT', (0, 0), (0, -1), "Helvetica", 9),
        ('FONT', (1, 0), (1, -1), "Helvetica-Bold", 9),
        ('GRID', (0, 0), (-1, -1), 0.25, colors.black),
        ('ALIGN', (0, 1), (0, -1), 'RIGHT'),
        ('ALIGN', (1, 1), (1, -1), 'LEFT'),
        ('FONT', (0, 0), (0, 0), "Helvetica", 7),
        ('SPAN', (0, 0), (-1, 0)),
        ('BACKGROUND', (0, 0), (-1, 0), COULEUR_FOND),
    ])
    tableau = Table(dataTableau, largeursColonnes)
    tableau.setStyle(style)
    return [tableau]


def construire_table_grille(entetes, lignes, largeursColonnes, alignements, styles, titre_intro=None, espace_avant=20):
    """
    Construit une table horizontale générique avec la même mise en forme que la liste des prestations.
    `lignes` est une liste de tuples de valeurs brutes (ou Flowables déjà instanciés).
    """
    if not lignes:
        return []

    elements = []
    if titre_intro:
        elements.append(Spacer(0, espace_avant))
        elements.append(Paragraph(u"<i>%s</i>" % titre_intro, styles["intro"]))
        elements.append(Spacer(0, espace_avant))
    elif espace_avant > 0:
        elements.append(Spacer(0, espace_avant))

    paraStyle = styles["detail_grille"]
    dataTableau = [tuple(entetes)]

    for ligne in lignes:
        row = []
        for idx, val in enumerate(ligne):
            if hasattr(val, "wrap"):
                row.append(val)
            else:
                texte = "" if val is None else str(val)
                align = alignements[idx].lower() if idx < len(alignements) else "left"
                if align in ("center", "right"):
                    row.append(Paragraph(u"<para align='%s'>%s</para>" % (align, texte), paraStyle))
                else:
                    row.append(Paragraph(texte, paraStyle))
        dataTableau.append(tuple(row))

    style_cmds = [
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.25, colors.black),
        ('FONT', (0, 0), (-1, -1), "Helvetica", 7),
        ('TOPPADDING', (0, 1), (-1, -1), 1),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 3),
        # Ligne Entetes
        ('FONT', (0, 0), (-1, 0), "Helvetica", 7),
        ('BACKGROUND', (0, 0), (-1, 0), COULEUR_FOND),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
    ]

    for idx, align in enumerate(alignements):
        style_cmds.append(('ALIGN', (idx, 1), (idx, -1), align.upper()))

    tableau = Table(dataTableau, largeursColonnes)
    tableau.setStyle(TableStyle(style_cmds))
    elements.append(tableau)
    return elements


def construire_section_reglements(listeReglements, styles):
    """
    Gère l'affichage des règlements :
    - 1 règlement : tableau vertical (libellés / valeurs)
    - > 1 règlement : table horizontale avec titres de colonnes et même style que les prestations
    """
    if not listeReglements:
        return []

    if len(listeReglements) == 1:
        return construire_reglement_unique(listeReglements[0], styles)

    entetes = ("Date","Différé","Mode","N°","Payeur","Émetteur","Montant")
    largeursColonnes = [50, 25, 80, 40, 80, 90, 45]
    alignements = ["CENTER", "LEFT", "LEFT", "LEFT", "LEFT", "RIGHT"]

    lignes = []
    for reg in listeReglements:
        lignes.append((
            reg.get("dateReglement"),
            reg.get("attente", ""),
            reg.get("nomMode", ""),
            reg.get("numPiece", ""),
            reg.get("nomPayeur", ""),
            reg.get("nomEmetteur", ""),
            reg.get("montantStr", ""),
        ))

    return construire_table_grille(
        entetes=entetes,
        lignes=lignes,
        largeursColonnes=largeursColonnes,
        alignements=alignements,
        styles=styles,
        titre_intro="Détail des règlements :",
        espace_avant=20,
    )


def construire_section_prestations(listePrestations, styles):
    """ Construit le tableau de la liste des prestations. """
    if not listePrestations:
        return []

    entetes = ("Date", "Activité", "Inscrit", "Intitulé", "Part utilisée")
    largeursColonnes = [50, 95, 70, 135, 50]
    alignements = ["CENTER", "LEFT", "LEFT", "LEFT", "RIGHT"]

    lignes = []
    for dictPrestation in listePrestations:
        date_str = DateDDEnFr(dictPrestation["date"])
        ventilation_str = "%.2f %s" % (dictPrestation["ventilation"], SYMBOLE)
        lignes.append((
            date_str,
            dictPrestation["nomActivite"],
            dictPrestation["prenomIndividu"],
            dictPrestation["label"],
            ventilation_str,
        ))

    return construire_table_grille(
        entetes=entetes,
        lignes=lignes,
        largeursColonnes=largeursColonnes,
        alignements=alignements,
        styles=styles,
        titre_intro="En paiement des prestations suivantes :",
        espace_avant=20,
    )


def finaliser_document(doc, nomDoc, story, afficherDoc=True):
    """ Compile le PDF et ouvre le fichier externe si demandé. """
    try:
        doc.build(story)
        if afficherDoc:
            FonctionsPerso.LanceFichierExterne(nomDoc)
    except Exception as err:
        mess = f"Erreur dans ouverture PDF : {err}"
        print(mess)
        if "Permission denied" in str(err):
            mess = "Noethys ne peut pas créer le PDF.\n\nVeuillez vérifier qu'un autre PDF n'est pas déjà ouvert en arrière-plan..."
        wx.MessageBox(mess, "Erreur d'édition", wx.OK | wx.ICON_ERROR)


class Impression():
    def __init__(self, dictValeurs={}, IDmodele=None, nomDoc=None, afficherDoc=True):
        global DICT_VALEURS
        DICT_VALEURS = dictValeurs

        doc, nomDoc = initialiser_document(IDmodele=IDmodele, nomDoc=nomDoc)
        styles = creer_styles()

        story = []
        story.extend(construire_titre(styles))
        story.extend(construire_intro(DICT_VALEURS.get("intro"), styles, espace_apres=20))

        # ------------------- TABLEAU REGLEMENTS -----------------
        listeReglements = DICT_VALEURS.get("reglements") or []
        story.extend(construire_section_reglements(listeReglements, styles))

        # --------------------- LISTE DES PRESTATIONS ----------------
        listePrestations = dictValeurs.get("prestations") or []
        story.extend(construire_section_prestations(listePrestations, styles))

        # Enregistrement et ouverture du PDF
        finaliser_document(doc, nomDoc, story, afficherDoc=afficherDoc)