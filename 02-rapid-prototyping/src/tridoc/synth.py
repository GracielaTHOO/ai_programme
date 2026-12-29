"""Générateur de demandes écrites synthétiques et de leurs pièces jointes, annotées.

Tout est fictif : adhérents, professionnels de santé, montants, numéros. Le générateur utilise
``random.Random`` de la bibliothèque standard, dont les tirages sont stables d'une version de
Python à l'autre (leçon du projet 1, où NumPy changeait les tirages entre versions).

Chaque demande porte sa vérité terrain : motif, urgence, réclamation, type et champs de chaque
pièce, pièces manquantes. Le rendu en PDF (natif ou scanné) est fait par ``tridoc.documents``.
"""

from __future__ import annotations

import random
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta

from tridoc.referentiel import CANAUX, PIECES_ATTENDUES, POIDS_MOTIFS, pieces_manquantes

DATE_REF = date(2026, 11, 2)
"""Début de la période de réception simulée (les demandes s'étalent sur 6 semaines)."""

PRENOMS = (
    "Camille",
    "Nadia",
    "Julien",
    "Sophie",
    "Mamadou",
    "Léa",
    "Thomas",
    "Fatima",
    "Hugo",
    "Chloé",
    "Karim",
    "Manon",
    "Lucas",
    "Inès",
    "Antoine",
    "Aïcha",
    "Nicolas",
    "Emma",
    "Youssef",
    "Claire",
    "Mathieu",
    "Sarah",
    "Pierre",
    "Linh",
    "Océane",
    "Rachid",
)
NOMS = (
    "Martin",
    "Bernard",
    "Diallo",
    "Petit",
    "Nguyen",
    "Moreau",
    "Laurent",
    "Benali",
    "Garcia",
    "Roux",
    "Fontaine",
    "Mercier",
    "Haddad",
    "Lefèvre",
    "Traoré",
    "Girard",
    "Bonnet",
    "Dupuis",
    "Lambert",
    "Mendes",
    "Rousseau",
    "Kaya",
    "Faure",
    "Chevalier",
)
VILLES = (
    ("33000", "Bordeaux"),
    ("69003", "Lyon"),
    ("31000", "Toulouse"),
    ("44000", "Nantes"),
    ("59000", "Lille"),
    ("13005", "Marseille"),
    ("35000", "Rennes"),
    ("67000", "Strasbourg"),
)
RUES = (
    "rue des Lilas",
    "avenue de la Gare",
    "place du Marché",
    "rue Victor Hugo",
    "chemin des Vignes",
    "boulevard Pasteur",
    "impasse des Tilleuls",
    "rue de la Paix",
)
OPTICIENS = ("Optique du Port", "Lunetterie Bellevue", "Vision Plus Centre", "Atelier Optique 21")
DENTISTES = (
    "Cabinet dentaire des Tilleuls",
    "Centre dentaire Saint-Jean",
    "Dr Morel, chirurgien-dentiste",
    "Cabinet du Dr Abiteboul",
)
MEDECINS = (
    "Dr Lemaire, rhumatologue",
    "Dr Benhamou, cardiologue",
    "Dr Petitjean, généraliste",
    "Dr Ferrand, ophtalmologue",
    "Laboratoire Analyses Sud",
)
CLINIQUES = (
    "Clinique des Cèdres",
    "Hôpital privé de la Rive",
    "Clinique Saint-Roch",
    "Polyclinique du Lac",
)
EMPLOYEURS = (
    "Société Atlantique Services",
    "Groupe Horizon Logistique",
    "Mairie de Pessac",
    "Boulangerie Lemoine",
)


@dataclass
class Piece:
    """Pièce jointe : type, champs vérité terrain et texte rendu dans le document."""

    id: str
    type: str
    degradation: str  # "" (PDF natif), "leger", "moyen" ou "fort" (scan)
    champs: dict[str, str]
    lignes: list[str]


@dataclass
class Demande:
    """Demande d'un adhérent et sa vérité terrain."""

    id: str
    canal: str
    date_reception: str
    adherent: str
    numero_adherent: str
    objet: str
    texte: str
    motif: str
    urgence: bool
    reclamation: bool
    pieces: list[Piece] = field(default_factory=list)
    pieces_manquantes: list[str] = field(default_factory=list)
    degradation_courrier: str = ""  # qualité du scan du courrier (canal courrier seulement)

    def annotation(self) -> dict:
        """Vérité terrain sérialisable (sans le texte rendu des pièces)."""
        d = asdict(self)
        for p in d["pieces"]:
            p.pop("lignes")
        return d


# --------------------------------------------------------------------------- utilitaires


def montant(x: float) -> str:
    """Formate un montant à la française : ``1 234,50 €`` (espace fine insécable évitée)."""
    entier, dec = f"{x:,.2f}".split(".")
    return f"{entier.replace(',', ' ')},{dec} €"


def _date_fr(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def _choix_pondere(rng: random.Random, poids: dict[str, float]) -> str:
    return rng.choices(list(poids), weights=list(poids.values()), k=1)[0]


# --------------------------------------------------------------------------- pièces


def _piece_devis_optique(rng: random.Random, pid: str, d: date, degradation: str) -> Piece:
    pro = rng.choice(OPTICIENS)
    monture = rng.choice([89.0, 120.0, 149.0, 189.0, 230.0])
    verre = rng.choice([95.0, 140.0, 210.0, 285.0, 340.0])
    total = monture + 2 * verre
    secu = round(rng.choice([0.05, 0.09, 0.15]) + 2 * rng.choice([0.0, 4.5, 12.04]), 2)
    rac = round(total - secu, 2)
    date_devis = d - timedelta(days=rng.randint(1, 20))
    lignes = [
        pro.upper(),
        f"{rng.randint(1, 80)} {rng.choice(RUES)} - {' '.join(rng.choice(VILLES))}",
        "DEVIS NORMALISÉ OPTIQUE",
        f"Date du devis : {_date_fr(date_devis)}",
        f"Monture : {montant(monture)}",
        f"Verre droit : {montant(verre)}",
        f"Verre gauche : {montant(verre)}",
        f"Montant total : {montant(total)}",
        f"Remboursement Sécurité sociale : {montant(secu)}",
        f"Reste à charge avant complémentaire : {montant(rac)}",
        "Devis valable 3 mois.",
    ]
    champs = {
        "montant_total": f"{total:.2f}",
        "part_secu": f"{secu:.2f}",
        "reste_a_charge": f"{rac:.2f}",
        "professionnel": pro,
        "date": _date_fr(date_devis),
    }
    return Piece(pid, "devis_optique", degradation, champs, lignes)


def _piece_devis_dentaire(rng: random.Random, pid: str, d: date, degradation: str) -> Piece:
    pro = rng.choice(DENTISTES)
    actes = rng.sample(
        [
            ("Couronne céramo-métallique", 540.0, 84.0),
            ("Inlay-core", 230.0, 63.0),
            ("Bridge 3 éléments", 1450.0, 195.0),
            ("Implant (hors nomenclature)", 1200.0, 0.0),
            ("Détartrage", 48.0, 20.16),
        ],
        k=rng.randint(1, 3),
    )
    total = sum(a[1] for a in actes)
    secu = round(sum(a[2] for a in actes), 2)
    rac = round(total - secu, 2)
    date_devis = d - timedelta(days=rng.randint(1, 20))
    lignes = [
        pro.upper(),
        f"{rng.randint(1, 80)} {rng.choice(RUES)} - {' '.join(rng.choice(VILLES))}",
        "DEVIS POUR TRAITEMENT ET ACTES BUCCO-DENTAIRES",
        f"Date du devis : {_date_fr(date_devis)}",
        *(f"{nom} : {montant(prix)}" for nom, prix, _ in actes),
        f"Montant total des honoraires : {montant(total)}",
        f"Remboursement Sécurité sociale : {montant(secu)}",
        f"Reste à charge : {montant(rac)}",
    ]
    champs = {
        "montant_total": f"{total:.2f}",
        "part_secu": f"{secu:.2f}",
        "reste_a_charge": f"{rac:.2f}",
        "professionnel": pro,
        "date": _date_fr(date_devis),
    }
    return Piece(pid, "devis_dentaire", degradation, champs, lignes)


def _piece_facture(rng: random.Random, pid: str, d: date, degradation: str) -> Piece:
    pro = rng.choice(MEDECINS + OPTICIENS)
    total = rng.choice([25.0, 30.0, 50.0, 60.0, 80.0, 120.0, 189.0])
    lignes = [
        pro.upper(),
        f"FACTURE N° F{rng.randint(10000, 99999)}",
        f"Date : {_date_fr(d - timedelta(days=rng.randint(3, 60)))}",
        f"Consultation / prestation : {montant(total)}",
        f"Total réglé : {montant(total)}",
        "Acquittée - payé par carte bancaire",
    ]
    return Piece(
        pid, "facture", degradation, {"professionnel": pro, "montant_total": f"{total:.2f}"}, lignes
    )


def _piece_attestation(rng: random.Random, pid: str, d: date, degradation: str, nom: str) -> Piece:
    emetteur = rng.choice(EMPLOYEURS + ("Mutuelle Horizon Santé", "Caisse primaire"))
    objet = rng.choice(
        [
            "atteste que la personne ci-dessous bénéficie d'une complémentaire santé collective",
            "atteste de l'adhésion à un nouveau contrat à compter du 1er janvier 2027",
            "atteste de l'ouverture des droits à l'assurance maladie",
        ]
    )
    lignes = [
        emetteur.upper(),
        "ATTESTATION",
        f"Nous soussignés, {emetteur}, {objet} :",
        f"Bénéficiaire : {nom}",
        f"Fait le {_date_fr(d - timedelta(days=rng.randint(1, 30)))}",
        "Pour faire valoir ce que de droit.",
    ]
    return Piece(pid, "attestation", degradation, {"emetteur": emetteur}, lignes)


def _iban_fictif(rng: random.Random) -> str:
    """IBAN français au format valide (clé correcte) mais à code banque fictif 99999."""
    bban = (
        f"99999{rng.randint(0, 99999):05d}{rng.randint(0, 10**11 - 1):011d}{rng.randint(0, 96):02d}"
    )
    numerique = int(bban + "152700")  # F=15, R=27, clé provisoire 00
    cle = 98 - numerique % 97
    brut = f"FR{cle:02d}{bban}"
    return " ".join(brut[i : i + 4] for i in range(0, len(brut), 4))


def _piece_rib(rng: random.Random, pid: str, degradation: str, nom: str) -> Piece:
    iban = _iban_fictif(rng)
    lignes = [
        "BANQUE FICTIVE DU LITTORAL",
        "RELEVÉ D'IDENTITÉ BANCAIRE",
        f"Titulaire du compte : {nom.upper()}",
        f"IBAN : {iban}",
        "BIC : BFLTFRPPXXX",
    ]
    return Piece(pid, "rib", degradation, {"titulaire": nom, "iban": iban}, lignes)


def _piece_compte_rendu(rng: random.Random, pid: str, d: date, degradation: str, nom: str) -> Piece:
    medecin = rng.choice(MEDECINS)
    clinique = rng.choice(CLINIQUES)
    acte = rng.choice(
        [
            "arthroscopie du genou",
            "pose de prothèse de hanche",
            "cholécystectomie",
            "chirurgie de la cataracte",
        ]
    )
    lignes = [
        clinique.upper(),
        "COMPTE RENDU DE CONSULTATION PRÉOPÉRATOIRE",
        f"Patient : {nom}",
        f"Médecin : {medecin}",
        f"Indication opératoire : {acte}.",
        f"Hospitalisation programmée le {_date_fr(d + timedelta(days=rng.randint(3, 40)))}.",
        "Durée prévisible du séjour : 2 à 4 jours.",
    ]
    return Piece(
        pid, "compte_rendu", degradation, {"etablissement": clinique, "medecin": medecin}, lignes
    )


def _piece_autre(rng: random.Random, pid: str, d: date, degradation: str, nom: str) -> Piece:
    modele = rng.choice(
        [
            [
                "FACTURE D'ÉLECTRICITÉ",
                f"Client : {nom}",
                "Énergie Ouest - justificatif de domicile",
                f"Période : du {_date_fr(d - timedelta(days=60))} au {_date_fr(d)}",
            ],
            ["CARTE DE TIERS PAYANT", f"Bénéficiaire : {nom}", "Mutuelle Alizé (copie)"],
            [
                "COURRIER DE LA CAISSE PRIMAIRE",
                "Relevé de prestations",
                f"Assuré : {nom}",
                "Aucun remboursement complémentaire n'a été transmis.",
            ],
        ]
    )
    return Piece(pid, "autre", degradation, {}, modele)


def _fabriquer_piece(
    rng: random.Random, type_: str, pid: str, d: date, degradation: str, nom: str
) -> Piece:
    if type_ == "devis_optique":
        return _piece_devis_optique(rng, pid, d, degradation)
    if type_ == "devis_dentaire":
        return _piece_devis_dentaire(rng, pid, d, degradation)
    if type_ == "facture":
        return _piece_facture(rng, pid, d, degradation)
    if type_ == "attestation":
        return _piece_attestation(rng, pid, d, degradation, nom)
    if type_ == "rib":
        return _piece_rib(rng, pid, degradation, nom)
    if type_ == "compte_rendu":
        return _piece_compte_rendu(rng, pid, d, degradation, nom)
    if type_ == "autre":
        return _piece_autre(rng, pid, d, degradation, nom)
    raise KeyError(f"Type de pièce inconnu : {type_}")


# --------------------------------------------------------------------------- messages

CORPS: dict[str, tuple[str, ...]] = {
    "question_remboursement": (
        "Bonjour, je ne retrouve pas le versement pour mes séances de kinésithérapie, "
        "pouvez-vous regarder ?",
        "slt, la sécu m'a remboursé mais pas vous, il se passe quoi ?",
        "Je souhaiterais savoir si mes frais de podologue ouvrent droit à une participation de "
        "votre part.",
        "Votre relevé mentionne un montant que je n'arrive pas à rapprocher de ce que j'ai payé "
        "chez le médecin.",
        "Je n'ai toujours pas reçu le remboursement de ma consultation chez le spécialiste. "
        "Pouvez-vous me dire où en est le dossier ?",
        "Pourriez-vous m'indiquer pourquoi la part mutuelle de ma facture n'a pas été versée ? "
        "La Sécurité sociale a bien remboursé sa part.",
        "Je vous envoie ma facture : quel montant allez-vous me rembourser ?",
        "Le remboursement reçu ne correspond pas à ce que je pensais, pouvez-vous m'expliquer "
        "le calcul ?",
        "Bonjour, j'ai payé une séance d'ostéopathie, est-elle prise en charge par mon contrat ?",
    ),
    "attestation": (
        "Mon employeur exige un justificatif d'adhésion à une complémentaire, pouvez-vous me le "
        "fournir ?",
        "J'ai égaré ma carte d'adhérent, est-il possible d'en recevoir un duplicata ?",
        "Merci de m'adresser un certificat d'affiliation pour l'école de mes enfants.",
        "Il me faut une preuve de couverture santé pour mon dossier administratif.",
        "Pourriez-vous m'envoyer une attestation de droits à jour pour mon employeur ?",
        "J'ai besoin de ma carte de tiers payant pour l'année prochaine, je ne l'ai pas reçue.",
        "Merci de me faire parvenir une attestation de mutuelle pour la crèche.",
        "Mon pharmacien me demande une attestation de tiers payant, pouvez-vous me l'envoyer ?",
    ),
    "devis": (
        "L'audioprothésiste m'a remis une proposition chiffrée, pouvez-vous l'étudier ?",
        "Avant de signer chez l'orthodontiste, j'aimerais connaître votre participation sur son "
        "estimation.",
        "Voici l'estimation de mon opticien pour des verres progressifs : combien serai-je "
        "remboursée ?",
        "Pouvez-vous simuler la prise en charge du plan de traitement proposé par mon dentiste ?",
        "Je vous transmets le devis de mon opticien. Pouvez-vous me dire combien la mutuelle "
        "prendra en charge ?",
        "Voici le devis de mon dentiste pour une couronne, quelle sera ma prise en charge ?",
        "Avant de commander mes lunettes, je souhaite connaître le montant remboursé sur ce devis.",
        "Mon dentiste m'a remis un devis, merci de me confirmer le remboursement prévu.",
    ),
    "changement_situation": (
        "Nous avons déménagé, merci de noter notre nouvelle adresse.",
        "Suite à mon mariage, je vous demande de modifier mon nom d'usage.",
        "Veuillez utiliser dorénavant le compte bancaire indiqué sur le document joint.",
        "Mon numéro de téléphone et mon adresse mail ont changé, merci de mettre mon dossier à "
        "jour.",
        "J'ai changé de banque, vous trouverez mon nouveau RIB ci-joint pour les remboursements.",
        "Merci de mettre à jour mes coordonnées bancaires avec le RIB joint.",
        "Je viens de déménager et j'ai aussi changé de compte bancaire, voici mon RIB.",
        "Merci d'enregistrer mon nouveau relevé d'identité bancaire.",
    ),
    "prise_en_charge_hospi": (
        "L'établissement où je serai hospitalisé réclame votre accord avant mon entrée.",
        "Ma mère doit entrer en centre de rééducation, quelle démarche pour la prise en charge "
        "du séjour ?",
        "Je serai opéré à l'hôpital le mois prochain, pouvez-vous adresser l'accord de prise en "
        "charge ?",
        "La clinique attend votre engagement de prise en charge pour les frais de séjour.",
        "Je dois être opérée prochainement, pouvez-vous envoyer une prise en charge "
        "à la clinique ?",
        "Mon hospitalisation est programmée, la clinique me demande l'accord de prise en charge "
        "de la mutuelle.",
        "Je vous joins le compte rendu du chirurgien pour la demande de prise en charge "
        "hospitalière.",
        "Pouvez-vous transmettre la prise en charge pour la chambre particulière lors de mon "
        "séjour en clinique ?",
    ),
    "reclamation": (
        "Je souhaite signaler une erreur grave dans le traitement de mon dossier et obtenir "
        "réparation.",
        "Votre service a commis une faute : on m'a prélevé un montant erroné, je demande une "
        "régularisation immédiate.",
        "Je déplore l'attitude de votre conseillère lors de mon appel et je souhaite que ce soit "
        "pris en compte.",
        "Par la présente, je formule une réclamation au sujet de vos délais de traitement.",
        "Je conteste le refus de remboursement qui m'a été notifié, je le trouve injustifié.",
        "C'est la troisième fois que j'écris sans réponse. Je souhaite déposer une réclamation "
        "officielle.",
        "Je suis très mécontent du traitement de mon dossier et j'envisage de saisir le médiateur.",
        "Votre conseiller m'a donné une information fausse au téléphone, je demande réparation.",
        "Je vous adresse une réclamation : mes cotisations ont été prélevées deux fois ce mois-ci.",
    ),
    "resiliation": (
        "Je vous notifie ma volonté de ne pas renouveler mon adhésion à l'échéance.",
        "Je pars m'installer à l'étranger et je souhaite clôturer mon contrat.",
        "Mon conjoint m'inscrit sur sa mutuelle d'entreprise, merci de mettre fin à mon contrat.",
        "Comment puis-je mettre un terme à la garantie de mon enfant devenu étudiant ?",
        "Je souhaite résilier mon contrat, mon nouvel employeur me fait adhérer à sa mutuelle.",
        "Merci de procéder à la résiliation de mon adhésion au 31 décembre.",
        "Je vous informe de ma décision de mettre fin à mon contrat, vous trouverez "
        "l'attestation de ma nouvelle complémentaire.",
        "Suite à mon changement d'emploi, je demande la résiliation de ma mutuelle individuelle.",
    ),
    "autre": (
        "Ma fille vient de naître, comment la déclarer comme bénéficiaire ?",
        "Je n'arrive pas à réinitialiser mon mot de passe sur votre site.",
        "Pouvez-vous m'envoyer le détail des garanties des différentes formules ?",
        "Existe-t-il une permanence dans ma ville où je pourrais vous rencontrer ?",
        "Pouvez-vous me rappeler au sujet des garanties de mon contrat ? Je réfléchis à changer "
        "de formule.",
        "Je souhaite ajouter mon fils nouveau-né à mon contrat, comment faire ?",
        "Je n'arrive plus à me connecter à mon espace adhérent.",
        "Quels sont les horaires de votre agence de Bordeaux ?",
        "Je voudrais recevoir mes relevés par courrier plutôt que par mail.",
    ),
}

OBJETS: dict[str, tuple[str, ...]] = {
    "question_remboursement": ("Remboursement", "Question remboursement", "Ma facture", ""),
    "attestation": ("Attestation", "Demande d'attestation", "Tiers payant", ""),
    "devis": ("Devis", "Devis lunettes", "Devis dentaire", "Prise en charge devis"),
    "changement_situation": ("Nouveau RIB", "Changement de coordonnées", "RIB", ""),
    "prise_en_charge_hospi": ("Hospitalisation", "Prise en charge clinique", "Opération", ""),
    "reclamation": ("Réclamation", "Contestation", "Mécontentement", "Relance"),
    "resiliation": ("Résiliation", "Fin de contrat", "Résiliation adhésion", ""),
    "autre": ("Question", "Demande d'information", "Contrat", ""),
}

# Marqueurs d'insatisfaction ajoutés à des demandes dont le motif principal n'est pas la
# réclamation : la demande devient une réclamation au sens de la recommandation ACPR.
MARQUEURS_RECLAMATION = (
    "Je suis très déçue de vos délais et je tiens à exprimer mon mécontentement.",
    "C'est inadmissible, je vous ai déjà relancés deux fois.",
    "Si rien n'est fait, je saisirai le médiateur de l'assurance.",
    "Je conteste formellement votre décision.",
    "Je trouve ce traitement inacceptable et j'attends des excuses.",
    "Votre manque de sérieux est scandaleux.",
    "Je vous tiens pour responsables du préjudice subi.",
    "Faute de réponse rapide, je porterai plainte.",
    "C'est la dernière fois que je vous écris avant d'engager un recours.",
)
# Formulations proches d'une réclamation qui n'en sont pas (pièges pour l'évaluation).
FAUX_AMIS_RECLAMATION = (
    "Ce n'est pas une réclamation, juste une question.",
    "Merci beaucoup pour votre réactivité la dernière fois.",
    "Je ne conteste rien, je voudrais simplement comprendre.",
    "Rien d'urgent, quand vous aurez le temps.",
    "Je ne suis pas mécontent, simplement curieux.",
)
MARQUEURS_URGENCE = (
    "C'est urgent, merci de traiter ma demande rapidement.",
    "J'en ai besoin avant la fin de la semaine.",
    "Merci de me répondre au plus vite, la situation est pressante.",
    "Il me faut une réponse aujourd'hui même.",
    "Merci de traiter ce dossier en priorité, c'est très pressé.",
    "J'ai besoin d'une réponse sous 48 heures.",
    "Le rendez-vous est demain, merci de faire vite.",
)
CONTEXTES = (
    "Je suis adhérente depuis plusieurs années.",
    "Je vous écris au nom de ma mère.",
    "J'ai déjà essayé de vous joindre par téléphone.",
    "Mon conseiller habituel est absent.",
    "",
    "",
    "",
)
SALUTATIONS = ("Bonjour,", "Madame, Monsieur,", "Bonjour Madame, Monsieur,", "Bonsoir,")
FORMULES = (
    "Cordialement,",
    "Bien cordialement,",
    "Merci d'avance,",
    "Veuillez agréer mes salutations distinguées,",
)

# Probabilités du scénario (hypothèses documentées dans docs/02-donnees-synthetiques.md).
P_RECLAMATION_SECONDAIRE = 0.08  # insatisfaction exprimée dans une demande d'un autre motif
P_FAUX_AMI = 0.06
P_URGENCE_EXPLICITE = 0.10
P_PIECE_MANQUANTE = 0.20  # pièce attendue oubliée par l'adhérent
P_PIECE_EN_PLUS = 0.25  # pièce non demandée jointe en plus
P_SCAN_PIECE_NUMERIQUE = 0.30  # pièce photographiée/scannée envoyée par mail ou espace adhérent
P_PIECE_RECLAMATION = 0.40  # une réclamation joint une facture ou un courrier
DEGRADATIONS = {"leger": 0.5, "moyen": 0.35, "fort": 0.15}  # qualité des scans
DELAI_URGENCE_HOSPI_J = 10  # une hospitalisation à moins de 10 jours est urgente


def _pieces_pour(rng: random.Random, motif: str) -> list[str]:
    """Types des pièces jointes, avant oubli éventuel."""
    types: list[str] = []
    for acceptes in PIECES_ATTENDUES[motif]:
        types.append(rng.choice(sorted(acceptes)))
    if motif == "question_remboursement" and rng.random() < 0.3:
        types.append("facture")
    if motif == "reclamation" and rng.random() < P_PIECE_RECLAMATION:
        types.append(rng.choice(["facture", "autre"]))
    return types


def generer_demande(rng: random.Random, num: int, prefixe: str = "D") -> Demande:
    """Génère une demande annotée."""
    motif = _choix_pondere(rng, POIDS_MOTIFS)
    canal = _choix_pondere(rng, CANAUX)
    d = DATE_REF + timedelta(days=rng.randint(0, 41))
    nom = f"{rng.choice(PRENOMS)} {rng.choice(NOMS)}"
    numero = f"AL{rng.randint(100000, 999999)}"

    phrases = [p for p in (rng.choice(CONTEXTES), rng.choice(CORPS[motif])) if p]
    reclamation = motif == "reclamation"
    if not reclamation and rng.random() < P_RECLAMATION_SECONDAIRE:
        phrases.append(rng.choice(MARQUEURS_RECLAMATION))
        reclamation = True
    elif not reclamation and rng.random() < P_FAUX_AMI:
        phrases.append(rng.choice(FAUX_AMIS_RECLAMATION))
    urgence = False
    if rng.random() < P_URGENCE_EXPLICITE:
        phrases.append(rng.choice(MARQUEURS_URGENCE))
        urgence = True

    # Pièces jointes.
    types = _pieces_pour(rng, motif)
    attendus = len(PIECES_ATTENDUES[motif])
    if attendus and rng.random() < P_PIECE_MANQUANTE:
        types.pop(rng.randrange(attendus))
    if rng.random() < P_PIECE_EN_PLUS:
        types.append(rng.choice(["autre", "attestation", "facture"]))

    did = f"{prefixe}{num:04d}"
    pieces = []
    for i, t in enumerate(types, start=1):
        scan = canal == "courrier" or rng.random() < P_SCAN_PIECE_NUMERIQUE
        degradation = _choix_pondere(rng, DEGRADATIONS) if scan else ""
        pieces.append(_fabriquer_piece(rng, t, f"{did}-P{i}", d, degradation, nom))

    # Urgence implicite : hospitalisation proche (date lue dans le compte rendu).
    for p in pieces:
        if p.type == "compte_rendu":
            ligne = next(x for x in p.lignes if x.startswith("Hospitalisation programmée"))
            jj, mm, aaaa = ligne.rsplit(" ", 1)[1].rstrip(".").split("/")
            if (date(int(aaaa), int(mm), int(jj)) - d).days < DELAI_URGENCE_HOSPI_J:
                urgence = True

    degradation_courrier = _choix_pondere(rng, DEGRADATIONS) if canal == "courrier" else ""
    texte = "\n\n".join(
        [
            rng.choice(SALUTATIONS),
            " ".join(phrases),
            f"{rng.choice(FORMULES)}\n{nom}\nN° adhérent : {numero}",
        ]
    )
    return Demande(
        id=did,
        canal=canal,
        date_reception=d.isoformat(),
        adherent=nom,
        numero_adherent=numero,
        objet=rng.choice(OBJETS[motif]),
        texte=texte,
        motif=motif,
        urgence=urgence,
        reclamation=reclamation,
        pieces=pieces,
        pieces_manquantes=pieces_manquantes(motif, [p.type for p in pieces]),
        degradation_courrier=degradation_courrier,
    )


def generer(n: int, graine: int, prefixe: str = "D", debut: int = 1) -> list[Demande]:
    """Génère ``n`` demandes annotées, de façon déterministe pour une graine donnée."""
    rng = random.Random(graine)
    return [generer_demande(rng, debut + i, prefixe) for i in range(n)]


P_SCAN_DEVIS = 0.43
"""Part de devis scannés dans le flux : 18 % de courriers + 30 % des pièces numériques restantes."""


def generer_devis(n: int, graine: int, prefixe: str = "V") -> list[Piece]:
    """Jeu complémentaire de devis (optique et dentaire à parts égales) pour mesurer l'extraction.

    Les 300 demandes de test ne contiennent qu'une vingtaine de devis : trop peu pour mesurer
    une exactitude de 95 % à quelques points près.
    """
    rng = random.Random(graine)
    pieces = []
    for i in range(1, n + 1):
        d = DATE_REF + timedelta(days=rng.randint(0, 41))
        degradation = _choix_pondere(rng, DEGRADATIONS) if rng.random() < P_SCAN_DEVIS else ""
        fabrique = _piece_devis_optique if i % 2 else _piece_devis_dentaire
        pieces.append(fabrique(rng, f"{prefixe}{i:03d}", d, degradation))
    return pieces
