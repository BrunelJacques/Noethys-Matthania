#!/usr/bin/env python

# -----------------------------------------------------------
# Application :    Noethys, gestion multi-activités
# Site internet :  www.noethys.com
# Auteur:           Ivan LUCAS
# Copyright:       (c) 2010-11 Ivan LUCAS
# Licence:         Licence GNU GPL
# -----------------------------------------------------------

import Chemins
from Utils import UTILS_Adaptations
import wx
import re
import sys
import datetime
import calendar
import FonctionsPerso as fp
from Utils import UTILS_Config
from dateutil.parser import parse, parserinfo
from dateutil import relativedelta
from Utils import UTILS_Dates
from Ctrl import CTRL_Saisie_heure

ID_AIDE = 5
ID_AUJOURDHUI = 10
ID_HIER = 20
ID_DEMAIN = 30
ID_SEMAINE_ACTUELLE = 100
ID_SEMAINE_PRECEDENTE = 110
ID_SEMAINE_SUIVANTE = 120
ID_MOIS_ACTUEL = 200
ID_MOIS_PRECEDENT = 210
ID_MOIS_SUIVANT = 220
ID_ANNEE_ACTUELLE = 300
ID_ANNEE_PRECEDENTE = 310
ID_ANNEE_SUIVANTE = 320

# expression régulière pour une date (JJ/MM/AAAA)
datePattern = re.compile(
    r"(?P<jour>[\d]{1,2})/(?P<mois>[\d]{1,2})/(?P<annee>[\d]{4})")

def Beep():
    print('\a')

def ValideDate(texte, date_min="01/01/1900", date_max="01/01/2999", avecMessages=True):
    message = "La date que vous venez de saisir ne semble pas valide !"
    """ Verificateur de validite de date """
    if texte == "  /  /    " or texte == "":
        return True

    listeErreurs = []

    # Recherche depuis l'expression régulière
    date = datePattern.match(texte)
    if date:
        # On vérifie que les chiffres existent
        jour = int(date.group("jour"))
        if jour == 0 or jour > 31:
            listeErreurs.append("le jour")
        mois = int(date.group("mois"))
        if mois == 0 or mois > 12:
            listeErreurs.append("le mois")
        annee = int(date.group("annee"))
        if annee < 1900 or annee > 2999:
            listeErreurs.append("l'année")

        # Affichage du message d'erreur
        if listeErreurs:
            # Message en cas de date incomplète
            if avecMessages == True:
                nbErreurs = len(listeErreurs)
                if nbErreurs == 1:
                    message = "Une incohérence a été détectée dans " + listeErreurs[0]
                else:
                    message = "Des incohérences ont été détectées dans " + \
                              listeErreurs[0]
                    if nbErreurs == 2:
                        message += " et " + listeErreurs[1]
                    elif nbErreurs == 3:
                        message += ", " + listeErreurs[1] + " et " + listeErreurs[2]
                message += " de la date que vous venez de saisir. Veuillez la vérifier."
                wx.MessageBox(message, "Erreur de date")
            return False
        else:
            # On vérifie que les dates sont comprises dans l'intervalle donné en paramètre
            date_min = int(str(date_min[6:10]) + str(date_min[3:5]) + str(date_min[:2]))
            date_max = int(str(date_max[6:10]) + str(date_max[3:5]) + str(date_max[:2]))
            date_sel = int(str(annee) + ('0' if mois < 10 else '') + str(mois) +
                           ('0' if jour < 10 else '') + str(jour))

            if date_sel < date_min:
                if avecMessages == True:
                    message = "La date que vous venez de saisir semble trop ancienne. Veuillez la vérifier."
                    wx.MessageBox(message, "Erreur de date")
                return False
            if date_sel > date_max:
                if avecMessages == True:
                    message = "La date que vous venez de saisir semble trop élevée. Veuillez la vérifier."
                    wx.MessageBox(message, "Erreur de date")
                return False

            # On vérifie que la date peut être transformée en Datetime
            try:
                datetime.date(year=annee, month=mois, day=jour)
            except:
                pass
            else:
                return True

    if avecMessages == True:
        wx.MessageBox(message, "Erreur de date")
    return False

def PeriodeMois(date=None,decaleJours=-25):
    if not isinstance(date,(datetime.date,datetime.datetime)):
        date = datetime.date.today()
    dt = date + datetime.timedelta(decaleJours)
    deb = datetime.date(dt.year,dt.month,1)
    fin = deb + datetime.timedelta(32) # va dans le mois suivant
    fin = datetime.date(fin.year,fin.month,1) # début du mois suivant
    fin = fin - datetime.timedelta(1)
    return [deb,fin]

class myparserinfo(parserinfo):
    JUMP = [" ", ".", ",", ";", "-", "/", "'",
            "at", "on", "and", "ad", "m", "t", "of",
            "st", "nd", "rd", "th"]

    WEEKDAYS = [("Lun", "Lundi"),
                ("Mar", "Mardi"),
                ("Mer", "Mercredi"),
                ("Jeu", "Jeudi"),
                ("Ven", "Vendredi"),
                ("Sam", "Samedi"),
                ("Dim", "Dimanche")]
    MONTHS = [("Jan", "Janvier"),
              ("Fév", "Février"),
              ("Mar", "Mars"),
              ("Avr", "Avril"),
              ("Mai", "Mai"),
              ("Juin", "Juin"),
              ("Juil", "Juillet"),
              ("Aoû", "Août"),
              ("Sept", "Septembre"),
              ("Oct", "Octobre"),
              ("Nov", "Novembre"),
              ("Déc", "Décembre"), ]
    HMS = [("h", "hour", "hours"),
           ("m", "minute", "minutes"),
           ("s", "second", "seconds")]
    AMPM = [("am", "a"),
            ("pm", "p")]
    UTCZONE = ["UTC", "GMT", "Z"]
    PERTAIN = ["of"]
    TZOFFSET = {}

    def __init__(self):
        parserinfo.__init__(self, dayfirst=True, yearfirst=False)

class Date(wx.TextCtrl):
    """ Contrôle Date simple """
    def __init__(self, parent, date_min="01/01/1900", date_max="01/01/2999",
                 size=(-1, -1), pos=wx.DefaultPosition):
        self.mask_date = UTILS_Config.GetParametre("mask_date", "##/##/####").replace('#',' ')
        self.separateur = self.mask_date.strip()[0]
        wx.TextCtrl.__init__(self, parent, -1, "",
                             style=wx.TE_CENTRE | wx.TE_PROCESS_ENTER,
                             size=size, pos=pos)
        if parent and isinstance(parent, wx.StaticBox):
            self.parent = parent.Parent
        else:
            self.parent = parent
        self.date_min = date_min
        self.date_max = date_max
        self.oldValue = ""
        self.startEndSelect = (0,0)
        largeur = 95
        if "linux" in sys.platform:
            largeur = 110
        self.SetMinSize((largeur, -1))
        self.Bind(wx.EVT_KEY_DOWN, self.OnKeyDown)
        #self.Bind(wx.EVT_TEXT, self.OnModif) # remplacé par KEY_DOWN
        self.Bind(wx.EVT_TEXT_ENTER, self.OnKillFocus)
        self.Bind(wx.EVT_KILL_FOCUS, self.OnKillFocus)
        self.Bind(wx.EVT_RIGHT_DOWN, self.OnContextMenu)
        self.Bind(wx.EVT_LEFT_DCLICK, self.OnDoubleClick)

    # mode replace au lieu d'insert
    def OnKeyDown(self,event):
        key = event.GetKeyCode()
        # Récupère le digit
        digit = fp.GetDigit(key)
        if not digit:
            # seuls les saisies de chiffres sont traités
            event.Skip()
            return

        pos = self.GetInsertionPoint()
        value = self.GetValue()

        # Replace the character at cursor if it exists
        if pos < len(value):
            self.Replace(pos, pos + 1, digit)
        else:
            self.WriteText(digit)
        new = self.GetValue()
        # Move cursor forward
        pas = 1
        # on saute le séparateur existant
        if len(new) > pos and new[pos+1:pos+2] == self.separateur :
            pas = 2
        # controle d'une saisie de l'année en deux digits
        lstDate = new.split(self.separateur)
        annee = lstDate[-1]
        if len(annee) == 4 and annee[:2] not in ('19','20'):
            # saisie courte
            lstDate[-1] = f"20{annee[:2]}"
            newDate = self.separateur.join(lstDate)
            self.SetValue(newDate)
            pas = len(newDate) - pos
        self.SetInsertionPoint(pos + pas)

    # exemple de fonctions wx.textCtrl
    """
    def OnText(self,event):
        # récupérer la partie selectionnée avant
        start, end = self.GetSelection()
        full_value = self.GetValue()
        selected_text = full_value[start:end]
        print(selected_text)
        # pour remplacer le texte
        self.Replace(start, end, "YOUR_REPLACEMENT")tc.Replace(start, end, "YOUR_REPLACEMENT")
        # alternative
        new_value = full_value[:start] + "YOUR_REPLACEMENT" + full_value[end:]
        self.SetValue(new_value)
    """

    def OnDoubleClick(self, event):
        pass

    def SetDate(self, date):
        """ Importe une date string ou datetime """
        if (not date) or date == "":
            return
        try:
            # Quelque soit le format, le change en datetime
            if type(date) == str:
                if date[2] == "/":
                    # Si c'est une date française
                    dateDD = datetime.date(year=int(date[6:10]), month=int(date[3:5]),
                                           day=int(date[:2]))
                else:
                    # Si c'est une date anglaise
                    dateDD = datetime.date(year=int(date[:4]), month=int(date[5:7]),
                                           day=int(date[8:10]))
            else:
                # Si c'est un datetime entre autre
                dateDD = date

            # Transformation en date française
            dateFR = UTILS_Dates.DateEngFr(str(dateDD))
            self.SetValue(dateFR)
            self.oldValue = dateFR
        except:
            pass

    def GetDate(self, FR=False):
        """ Récupère une date au format Datetime ou francaise"""
        dateFR = self.GetValue()
        if dateFR == "  /  /    " or dateFR == "":
            return None
        validation = ValideDate(dateFR, self.date_min, self.date_max, avecMessages=False)
        if not validation:
            return None
        dateDD = datetime.date(year=int(dateFR[6:10]), month=int(dateFR[3:5]),
                               day=int(dateFR[:2]))
        dateFR = UTILS_Dates.DateEngFr(str(dateDD))
        if FR:
            return dateFR
        else:
            return dateDD

    def OnKillFocus(self, evt):
        # Vérification de la date
        self.FonctionValiderDate()
        # Envoi un signal de changement de date au panel parent
        try:
            self.parent.OnChoixDate(evt)
        except:
            pass
        evt.Skip()

    def FonctionValiderDate(self):
        # Parser de la date en cas de format libre
        if self.GetValue() != "" :
            try:
                date = parse(self.GetValue(), myparserinfo())
                self.SetDate(
                    datetime.date(year=date.year, month=date.month, day=date.day))
            except:
                pass

        # Verifie la validite de la date
        validation = ValideDate(self.GetValue(), self.date_min, self.date_max)
        return validation

    def Validation(self):
        return self.FonctionValiderDate()

    def GetAge(self):
        # Calcul de l'age de la personne
        bday = self.GetDate()
        datedujour = datetime.date.today()
        age = (datedujour.year - bday.year) - int(
            (datedujour.month, datedujour.day) < (bday.month, bday.day))
        return age

    def OnContextMenu(self, event):
        """Ouverture du menu contextuel """
        menuPop = UTILS_Adaptations.Menu()

        item = wx.MenuItem(menuPop, ID_AUJOURDHUI, "Aujourd'hui")
        item.SetBitmap(wx.Bitmap(Chemins.GetStaticPath("Images/16x16/Date_actuelle.png"),
                                 wx.BITMAP_TYPE_PNG))
        menuPop.AppendItem(item)
        self.Bind(wx.EVT_MENU, self.OnActionMenu, id=ID_AUJOURDHUI)

        item = wx.MenuItem(menuPop, ID_HIER, "Hier")
        item.SetBitmap(
            wx.Bitmap(Chemins.GetStaticPath("Images/16x16/Date_precedente.png"),
                      wx.BITMAP_TYPE_PNG))
        menuPop.AppendItem(item)
        self.Bind(wx.EVT_MENU, self.OnActionMenu, id=ID_HIER)

        item = wx.MenuItem(menuPop, ID_DEMAIN, "Demain")
        item.SetBitmap(wx.Bitmap(Chemins.GetStaticPath("Images/16x16/Date_suivante.png"),
                                 wx.BITMAP_TYPE_PNG))
        menuPop.AppendItem(item)
        self.Bind(wx.EVT_MENU, self.OnActionMenu, id=ID_DEMAIN)

        menuPop.AppendSeparator()

        listeFonctions = [
            (ID_SEMAINE_ACTUELLE, "Semaine actuelle"),
            (ID_SEMAINE_PRECEDENTE, "Semaine précédente"),
            (ID_SEMAINE_SUIVANTE, "Semaine suivante"),
            (None, None),
            (ID_MOIS_ACTUEL, "Mois actuel"),
            (ID_MOIS_PRECEDENT, "Mois précédent"),
            (ID_MOIS_SUIVANT, "Mois suivant"),
            (None, None),
            (ID_ANNEE_ACTUELLE, "Année actuelle"),
            (ID_ANNEE_PRECEDENTE, "Année précédente"),
            (ID_ANNEE_SUIVANTE, "Année suivante"),
        ]
        for id, label in listeFonctions:
            if id == None:
                menuPop.AppendSeparator()
            else:
                sousMenu = UTILS_Adaptations.Menu()
                sousMenu.AppendItem(wx.MenuItem(menuPop, id + 1, "Date de début"))
                self.Bind(wx.EVT_MENU, self.OnActionMenu, id=id + 1)
                sousMenu.AppendItem(wx.MenuItem(menuPop, id + 2, "Date de fin"))
                self.Bind(wx.EVT_MENU, self.OnActionMenu, id=id + 2)
                item = menuPop.AppendMenu(sousMenu, label)

        menuPop.AppendSeparator()

        item = wx.MenuItem(menuPop, ID_AIDE, "Aide")
        item.SetBitmap(
            wx.Bitmap(Chemins.GetStaticPath("Images/16x16/Aide.png"), wx.BITMAP_TYPE_PNG))
        menuPop.AppendItem(item)
        self.Bind(wx.EVT_MENU, self.OnActionMenu, id=ID_AIDE)

        self.PopupMenu(menuPop)
        menuPop.Destroy()

    def OnActionMenu(self, event=None):
        id = event.GetId()
        dateJour = datetime.date.today()

        if id == ID_AUJOURDHUI:
            self.SetDate(dateJour)

        if id == ID_HIER:
            self.SetDate(dateJour - datetime.timedelta(days=1))

        if id == ID_DEMAIN:
            self.SetDate(dateJour + datetime.timedelta(days=1))

        # Semaine
        if id == ID_SEMAINE_ACTUELLE + 1:
            date = dateJour + relativedelta.relativedelta(weekday=relativedelta.MO(-1))
            self.SetDate(date)
        if id == ID_SEMAINE_ACTUELLE + 2:
            date = dateJour + relativedelta.relativedelta(weekday=relativedelta.MO(-1))
            self.SetDate(date + datetime.timedelta(days=6))

        if id == ID_SEMAINE_PRECEDENTE + 1:
            date = dateJour + relativedelta.relativedelta(weekday=relativedelta.SU(-1))
            self.SetDate(date - datetime.timedelta(days=6))
        if id == ID_SEMAINE_PRECEDENTE + 2:
            date = dateJour + relativedelta.relativedelta(weekday=relativedelta.SU(-1))
            self.SetDate(date)

        if id == ID_SEMAINE_SUIVANTE + 1:
            date = dateJour + relativedelta.relativedelta(weekday=relativedelta.MO(+1))
            self.SetDate(date)
        if id == ID_SEMAINE_SUIVANTE + 2:
            date = dateJour + relativedelta.relativedelta(weekday=relativedelta.MO(+1))
            self.SetDate(date + datetime.timedelta(days=6))

        # Mois
        if id == ID_MOIS_ACTUEL + 1:
            self.SetDate(datetime.date(dateJour.year, dateJour.month, 1))
        if id == ID_MOIS_ACTUEL + 2:
            mois = calendar.monthrange(dateJour.year, dateJour.month)
            self.SetDate(datetime.date(dateJour.year, dateJour.month, mois[1]))

        if id == ID_MOIS_PRECEDENT + 1:
            date = dateJour + relativedelta.relativedelta(months=-1)
            self.SetDate(datetime.date(date.year, date.month, 1))
        if id == ID_MOIS_PRECEDENT + 2:
            date = dateJour + relativedelta.relativedelta(months=-1)
            mois = calendar.monthrange(date.year, date.month)
            self.SetDate(datetime.date(date.year, date.month, mois[1]))

        if id == ID_MOIS_SUIVANT + 1:
            date = dateJour + relativedelta.relativedelta(months=+1)
            self.SetDate(datetime.date(date.year, date.month, 1))
        if id == ID_MOIS_SUIVANT + 2:
            date = dateJour + relativedelta.relativedelta(months=+1)
            mois = calendar.monthrange(date.year, date.month)
            self.SetDate(datetime.date(date.year, date.month, mois[1]))

        # Année
        if id == ID_ANNEE_ACTUELLE + 1:
            self.SetDate(datetime.date(dateJour.year, 1, 1))
        if id == ID_ANNEE_ACTUELLE + 2:
            self.SetDate(datetime.date(dateJour.year, 12, 31))

        if id == ID_ANNEE_PRECEDENTE + 1:
            date = dateJour + relativedelta.relativedelta(years=-1)
            self.SetDate(datetime.date(date.year, 1, 1))
        if id == ID_ANNEE_PRECEDENTE + 2:
            date = dateJour + relativedelta.relativedelta(years=-1)
            self.SetDate(datetime.date(date.year, 12, 31))

        if id == ID_ANNEE_SUIVANTE + 1:
            date = dateJour + relativedelta.relativedelta(years=+1)
            self.SetDate(datetime.date(date.year, 1, 1))
        if id == ID_ANNEE_SUIVANTE + 2:
            date = dateJour + relativedelta.relativedelta(years=+1)
            self.SetDate(datetime.date(date.year, 12, 31))

        if id == ID_AIDE:
            from Utils import UTILS_Aide
            UTILS_Aide.Aide("Slectionnerunedate")

# Contrôle Date avec Bouton Calendrier inclus
class Date2(wx.Panel):
    def __init__(self, parent, date_min="01/01/1910", date_max="01/01/2030",
                 activeCallback=True, size=(-1, -1), heure=False, pos=wx.DefaultPosition):
        wx.Panel.__init__(self, parent, id=-1, name="panel_date2", size=size, pos=pos,
                          style=wx.TAB_TRAVERSAL)
        if parent and isinstance(parent, wx.StaticBox):
            self.parent = parent.Parent
        else:
            self.parent = parent
        self.activeCallback = activeCallback
        self.heure = heure

        self.ctrl_date = Date(self, date_min, date_max)
        self.bouton_calendrier = wx.BitmapButton(self, -1, wx.Bitmap(
            Chemins.GetStaticPath(u"Images/16x16/Calendrier.png"), wx.BITMAP_TYPE_ANY))
        self.Bind(wx.EVT_BUTTON, self.OnBoutonCalendrier, self.bouton_calendrier)
        self.bouton_calendrier.SetToolTip(
            wx.ToolTip("Cliquez ici pour sélectionner la date dans le calendrier"))

        if heure == True:
            self.ctrl_heure = CTRL_Saisie_heure.Heure(self)

        grid_sizer_base = wx.FlexGridSizer(rows=1, cols=3, vgap=5, hgap=5)
        grid_sizer_base.Add(self.ctrl_date, 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 0)
        grid_sizer_base.Add(self.bouton_calendrier, 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL,
                            0)
        if heure == True:
            grid_sizer_base.Add(self.ctrl_heure, 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 0)

        self.SetSizer(grid_sizer_base)
        grid_sizer_base.Fit(self)
        self.Layout()

    def SetToolTipString(self, texte=""):
        self.ctrl_date.SetToolTip(wx.ToolTip(texte))

    def SetToolTip(self, tip=None):
        self.ctrl_date.SetToolTip(tip)

    def OnBoutonCalendrier(self, evt):
        from Dlg import DLG_calendrier_simple
        dlg = DLG_calendrier_simple.Dialog(self)
        if dlg.ShowModal() == wx.ID_OK:
            date = dlg.GetDate()
            self.ctrl_date.SetDate(date)
            self.OnChoixDate(evt)
        dlg.Destroy()

    def OnChoixDate(self, evt=None):
        # Envoi un signal de changement de date au panel parent
        if self.activeCallback == True and hasattr(self.parent, "OnChoixDate"):
            self.parent.OnChoixDate(evt)

    def SetDate(self, date):
        testdatetime = isinstance(date, (datetime.datetime, datetime.date))
        if type(date) == testdatetime or (isinstance(date, str) and ":" in date):
            self.ctrl_date.SetDate(
                datetime.datetime.strftime(UTILS_Dates.DateEngEnDateDDT(date),
                                           "%Y-%m-%d"))
            if self.heure == True:
                self.ctrl_heure.SetHeure(
                    datetime.datetime.strftime(UTILS_Dates.DateEngEnDateDDT(date),
                                               "%H:%M"))
        else:
            self.ctrl_date.SetDate(date)

    def GetDate(self, FR=False):
        if self.heure == False:
            return self.ctrl_date.GetDate(FR=FR)
        else:
            date = self.ctrl_date.GetDate()
            heure = self.ctrl_heure.GetHeure()
            if date == None or heure == None or heure == "  :  ":
                return None
            date_heure = datetime.datetime(year=date.year, month=date.month, day=date.day,
                                           hour=int(heure[:2]), minute=int(heure[3:]))
            return date_heure

    def FonctionValiderDate(self):
        return self.Validation()

    def Validation(self):
        if self.heure == False:
            return self.ctrl_date.FonctionValiderDate()
        else:
            date_valide = self.ctrl_date.FonctionValiderDate()
            if date_valide == False:
                return False

            heure = self.ctrl_heure.GetHeure()
            if heure == None or self.ctrl_heure.Validation() == False:
                dlg = wx.MessageDialog(self,
                                       "Vous devez obligatoirement saisir une heure valide !",
                                       "Erreur de saisie", wx.OK | wx.ICON_EXCLAMATION)
                dlg.ShowModal()
                dlg.Destroy()
                self.ctrl_heure.SetFocus()
                return False

            return True

    def GetAge(self):
        return self.ctrl_date.GetAge()

    def SetInsertionPoint(self, position=0):
        self.ctrl_date.SetInsertionPoint(position)

    def SetFocus(self):
        self.ctrl_date.SetFocus()

# Saisie d'une période avec Boutons Calendrier inclus
class Periode(wx.Panel):
    # pour positionnement debut fin horizontal : flexGridParams=(1,5,0,4)
    """ pour positionnement debut fin vertical : flexGridParams=(2,2,5,5)
        flexGrid: (nblignes, nbcolonnes, interligne, intercolonnes)
        si nbcolonnes est >4 il y aura des espaces sup entre début et fin
    """
    def __init__(self, parent,
                 periode = None,
                 size=(-1, -1),
                 pos=wx.DefaultPosition,
                 flexGridParams=(2, 2, 5, 5)):
        wx.Panel.__init__(self, parent, id=-1, name="periode", size=size, pos=pos)
        if not periode:
            periode = PeriodeMois(datetime.date.today())

        if parent and isinstance(parent, wx.StaticBox):
            self.parent = parent.Parent
        else:
            self.parent = parent
        self.periode = periode
        self.flexGridParams = flexGridParams
        # Période
        self.label_du = wx.StaticText(self, wx.ID_ANY, "Du")
        self.ctrl_date_debut = Date2(self)
        self.label_au = wx.StaticText(self, wx.ID_ANY, "au")
        self.ctrl_date_fin = Date2(self)

        # Properties
        self.ctrl_date_debut.SetToolTip(wx.ToolTip("Saisir le début de la période"))
        self.ctrl_date_fin.SetToolTip(wx.ToolTip("Saisir la fin de la période"))

        self.__do_layout()
        self.SetPeriode(self.periode)

    def __do_layout(self):
        sizer_base = wx.BoxSizer(wx.HORIZONTAL)

        grid_sizer_periode = wx.FlexGridSizer(*self.flexGridParams)
        grid_sizer_periode.Add(self.label_du, 0, wx.ALIGN_CENTER_VERTICAL, 0)
        grid_sizer_periode.Add(self.ctrl_date_debut, 0, wx.EXPAND, 0)
        # augmente les espaces entre les dates selon indiqué
        if self.flexGridParams[1] > 4:
            espace = (self.flexGridParams[1] - 4)*5 # 5pt par colonne supplémentaire à 4
            grid_sizer_periode.Add((espace,0), 0, 0, 0)
        grid_sizer_periode.Add(self.label_au, 0, wx.ALIGN_CENTER_VERTICAL, 0)
        grid_sizer_periode.Add(self.ctrl_date_fin, 0, wx.EXPAND, 0)
        sizer_base.Add(grid_sizer_periode, 1, wx.EXPAND | wx.ALL,10)

        self.SetSizer(sizer_base)
        self.Layout()

    def SetPeriode(self, periode=None):
        if periode:
            self.periode = periode
        self.ctrl_date_debut.SetDate(self.periode[0])
        self.ctrl_date_fin.SetDate(self.periode[1])

    def GetPeriode(self):
        return self.periode

    def OnChoixDate(self, evt=None):
        debut, fin = self.GetDateDebut(), self.GetDateFin()
        # incohérences dates saisies
        if fin < debut:
            Beep()
            if self.periode[0] == debut:
                # début inchangé, on l'aligne sur la fin
                self.periode = (fin, fin)
            else:
                # on aligne la fin sur le début
                self.periode = (debut, debut)
            self.SetPeriode(self.periode)
            mess = "On continue?\n\nLa fin et le début ont été mis en cohérence"
            ret = wx.MessageBox(mess,"DATE CORRIGEE",style=wx.YES_NO|wx.ICON_EXCLAMATION)
            if ret != wx.YES:
                return
        else:
            self.periode = (debut, fin)
        self.SetPeriode(self.periode)
        if hasattr(self.parent, 'OnChoixDate'):
            self.parent.OnChoixDate(evt)

    def GetDateDebut(self):
        return self.ctrl_date_debut.GetDate()

    def GetDateFin(self):
        return self.ctrl_date_fin.GetDate()


class MyFrame(wx.Frame):
    def __init__(self, *args, **kwds):
        wx.Frame.__init__(self, *args, **kwds)
        panel = wx.Panel(self, -1, name="panel_test")
        panel.OnChoixDate = self.OnChoixDate
        sizer_1 = wx.BoxSizer(wx.VERTICAL)
        sizer_1.Add(panel, 1, wx.ALL | wx.EXPAND)
        self.SetSizer(sizer_1)
        self.ctrl1 = Date(panel)
        self.ctrl1.SetDate(datetime.date.today())
        self.ctrl2 = Date2(panel, heure=True)
        self.bouton1 = wx.Button(panel, -1, "Tester la validité du ctrl 1")
        self.periode = Periode(panel,flexGridParams=(1,5,5,4))
        sizer_2 = wx.BoxSizer(wx.VERTICAL)
        sizer_2.Add(self.ctrl1, 1, wx.ALL | wx.EXPAND, 4)
        sizer_2.Add(self.ctrl2, 0, wx.ALL | wx.EXPAND, 4)
        sizer_2.Add(self.bouton1, 0, wx.ALL | wx.EXPAND, 4)
        sizer_2.Add(self.periode, 1, wx.ALL | wx.EXPAND, 4)
        panel.SetSizer(sizer_2)
        self.Layout()
        self.CentreOnScreen()
        self.Bind(wx.EVT_BUTTON, self.OnBouton1, self.bouton1)

    def OnBouton1(self, event):
        print(self.ctrl1.Validation())

    def OnChoixDate(self, evt=None):
        print("Event Saisie nouvelle date", )

if __name__ == '__main__':
    app = wx.App(0)
    # wx.InitAllImageHandlers()
    frame_1 = MyFrame(None, -1, "TEST", size=(800, 400))
    app.SetTopWindow(frame_1)
    frame_1.Show()
    app.MainLoop()
