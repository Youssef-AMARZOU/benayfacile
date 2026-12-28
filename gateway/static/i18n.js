/* Bénayfacile — interface en français (langue source) ou en anglais.

   Le français reste la langue du code et des livrables (note de calcul, Excel, plans DXF :
   documents réglementaires au Maroc). En anglais, l'interface est traduite au rendu :
   chaque texte affiché est cherché dans EN (correspondance exacte) puis dans MOTIFS
   (phrases contenant des valeurs). Le texte français d'origine est conservé, ce qui
   permet de rebasculer instantanément. Les contenus saisis par l'utilisateur (noms de
   projet, d'éléments) sont exclus via translate="no". */
'use strict';

const EN = new Map(Object.entries({
  // structure, navigation, réglages
  "Aller au contenu": "Skip to content", "Modules de calcul": "Design modules",
  "Projet": "Project", "Projet Robot": "Robot project", "Éléments": "Members", "Poteau": "Column", "Poutre": "Beam",
  "Semelles isolées": "Pad footings", "Semelles filantes": "Strip footings", "Voiles": "Shear walls", "Bâtiment": "Building",
  "Vérification sismique": "Seismic check", "Livrables": "Deliverables", "Synthèse de calcul": "Calculation summary",
  "Réglages": "Settings", "Votre bureau": "Your office", "Maître d'ouvrage": "Client", "Indice": "Revision",
  "Sans titre": "Untitled", "Les textes officiels BAEL et RPS font foi.": "The official BAEL and RPS texts prevail.",
  "Affichage": "Display", "Style": "Style", "Maroc": "Moroccan", "Stade": "Stadium", "Plan": "Blueprint", "Niveau": "Level", "Guidé": "Guided", "Expert": "Expert", "Thème": "Theme", "Auto": "Auto",
  "Clair": "Light", "Sombre": "Dark", "Taille du texte": "Text size", "Langue": "Language", "Normale": "Normal",
  "Grande": "Large", "Très grande": "Extra large", "Suit le réglage de Windows": "Follows the Windows setting",
  "Aides sous les champs, verdicts en clair, conseils": "Help under fields, plain-language verdicts, advice",
  "Écran dense, détail JSON, raccourcis clavier": "Dense screen, JSON detail, keyboard shortcuts",
  "Entrée : calculer. Alt + 1 à 9 : changer de module.": "Enter: calculate. Alt + 1 to 9: switch module.",
  "Moteur de calcul prêt": "Calculation engine ready", "vérification des services…": "checking services…",
  "Passerelle injoignable. Relancez Bénayfacile.": "Gateway unreachable. Restart Bénayfacile.",
  // projet Robot
  "Lecture du modèle Robot Structural Analysis et calcul de tous les éléments : poteaux, poutres, semelles, voiles (BAEL 91 rév. 99)":
    "Reads the Robot Structural Analysis model and designs every member: columns, beams, footings, shear walls (BAEL 91 rev. 99)",
  "Modèle": "Model",
  "Objet": "Purpose",
  "Architecte": "Architect",
  "Bureau de contrôle": "Control office",
  "Laboratoire (étude géotechnique)": "Laboratory (geotechnical study)",
  "Phase": "Stage",
  "Esquisse": "Sketch",
  "APS": "Outline design",
  "APD": "Detailed design",
  "Autorisation de construire": "Building permit",
  "DCE": "Tender documents",
  "Exécution": "Construction",
  "La note suit la présentation d’un bureau d’études : page de garde et intervenants, règlements, hypothèses, étude sismique, ferraillage par type avec un exemple de calcul détaillé, quantités, conclusion et réserves.": "The report follows an engineering office's layout: cover page and parties, codes, assumptions, seismic study, reinforcement by type with a detailed worked example, quantities, conclusion and reservations.",
  "Développé par M. Youssef AMARZOU — Digital & AI Engineer": "Developed by Mr. Youssef AMARZOU — Digital & AI Engineer",
  "Du modèle Robot au plan de ferraillage": "From the Robot model to the reinforcement drawings",
  "Lecture du modèle, calcul BAEL 91 / RPS 2011, note de calcul, Excel et plans DXF": "Model reading, BAEL 91 / RPS 2011 design, calculation report, Excel and DXF drawings",
  "Importer un classeur Excel": "Import an Excel workbook",
  "Sans Robot :": "Without Robot:",
  "Compléments": "Add-ons",
  "Dalles et balcons": "Slabs and balconies", "Planchers à corps creux": "Hollow-block floors",
  "Dalle pleine": "Solid slab",
  "Balcon en porte-à-faux": "Cantilever balcony",
  "Calculer la dalle": "Calculate the slab",
  "Calculer le balcon": "Calculate the balcony",
  "Résultat — dalle": "Result — slab",
  "Résultat — balcon": "Result — balcony",
  "Continuité du panneau": "Panel continuity",
  "Panneau de rive": "Edge panel",
  "Panneau intermédiaire": "Interior panel",
  "Panneau isolé (isostatique)": "Single panel (simply supported)",
  "Nappe supérieure (principale)": "Top layer (main)",
  "Chapeaux sur appuis": "Top bars over supports",
  "Logiciels sur ce poste": "Software on this computer",
  "logiciels dont Bénayfacile se sert, détectés sur ce poste": "software Bénayfacile relies on, detected on this computer",
  "Vérifier à nouveau": "Check again",
  "Installé": "Installed",
  "Non installé": "Not installed",
  "voir les compléments": "see the add-ons",
  "Logiciels utiles (Robot, tableur, lecteur DXF) :": "Useful software (Robot, spreadsheet, DXF viewer):",
  "Modèle Excel de Bénayfacile": "Bénayfacile Excel template",
  "Tous les compléments sont présents sur ce poste.": "All add-ons are present on this computer.",
  "Bénayfacile n'installe rien lui-même : les boutons ouvrent la page officielle de chaque éditeur dans votre navigateur. Après une installation, cliquez sur « Vérifier à nouveau ».": "Bénayfacile installs nothing itself: the buttons open each publisher's official page in your browser. After installing, click “Check again”.",
  "téléchargez le modèle Excel": "download the Excel template",
  ", remplissez-le, puis importez-le.": ", fill it in, then import it.",
  "Classeur Excel": "Excel workbook",
  "Hypothèses de l'import": "Import assumptions",
  "Données saisies dans le classeur importé ; efforts pris en valeur absolue.": "Data entered in the imported workbook; forces taken as absolute values.",
  "lf = 0,7 × hauteur d'étage quand la colonne lf est vide.": "lf = 0.7 × storey height when the lf column is empty.",
  "Pas de feuille Trame : le plan de fondation DXF ne sera pas dessiné (les détails le seront).": "No Trame sheet: the DXF foundation plan will not be drawn (the details will).",
  "Ouvrir un fichier Robot (.rtd)": "Open a Robot file (.rtd)",
  "Lire le projet déjà ouvert dans Robot": "Read the project already open in Robot",
  "Chemin du fichier Robot (.rtd)": "Robot file path (.rtd)",
  "Ouvrir dans Robot": "Open in Robot",
  "Choisissez votre fichier Robot : Bénayfacile le fait ouvrir et calculer par Robot, puis lit tous les éléments. Robot Structural Analysis doit être installé sur ce poste.": "Choose your Robot file: Bénayfacile has Robot open and analyse it, then reads every member. Robot Structural Analysis must be installed on this PC.",
  "Ouverture du projet dans Robot et analyse… Cela peut prendre quelques minutes.": "Opening the project in Robot and running the analysis… This can take a few minutes.",
  "Chemin complet du fichier, par exemple copié depuis l'Explorateur (Maj + clic droit, « Copier en tant que chemin d'accès »).": "Full file path, e.g. copied from File Explorer (Shift + right-click, “Copy as path”).", "Lire le modèle Robot": "Read the Robot model", "Essayer avec l'exemple R+4": "Try the G+4 example",
  "Ouvrez votre projet dans Robot et lancez l'analyse, puis lisez le modèle.": "Open your project in Robot and run the analysis, then read the model.",
  "Robot Structural Analysis n'est pas détecté. Ouvrez votre projet dans Robot, lancez l'analyse, puis réessayez.":
    "Robot Structural Analysis was not detected. Open your project in Robot, run the analysis, then try again.",
  "Pour découvrir Bénayfacile sans Robot, utilisez « Essayer avec l'exemple R+4 ».": "To explore Bénayfacile without Robot, use “Try the G+4 example”.",
  "Lecture du modèle…": "Reading the model…", "Source": "Source", "Niveaux": "Levels", "Poteaux": "Columns", "Poutres": "Beams",
  "Semelles": "Footings", "Exemple de démonstration R+4": "G+4 demonstration example", "Robot (lecture COM)": "Robot (COM link)",
  "Hypothèses de la simulation": "Simulation assumptions", "Hypothèses de la lecture": "Reading assumptions",
  "Poteaux : descente de charges par surfaces d'influence, ELU 1,35G + 1,5Q, lf = 0,7·l0.": "Columns: load take-down by tributary areas, ULS 1.35G + 1.5Q, lf = 0.7·l0.",
  "Poutres : M = pl²/10 en travée, V = 1,15·pl/2 (continuité forfaitaire).": "Beams: M = pl²/10 at mid-span, V = 1.15·pl/2 (simplified continuity).",
  "Semelles : efforts en pied des poteaux du RDC.": "Footings: forces at the base of the ground-floor columns.",
  "Voiles : efforts sismiques forfaitaires de démonstration.": "Shear walls: simplified demonstration seismic forces.",
  "Efforts : toutes les combinaisons ELU et ELS lues, sur 5 sections par barre ; N, Mx et My simultanés et signés.": "Forces: every ULS and SLS combination read, at 5 sections per bar; simultaneous signed N, Mx and My.",
  "lf = 0,7·l0 pour les poteaux (à adapter si nécessaire).": "lf = 0.7·l0 for columns (adjust if needed).",
  "Matériaux et sol": "Materials and soil", "Fissuration": "Cracking", "Peu préjudiciable": "Non-detrimental",
  "Préjudiciable": "Detrimental", "Très préjudiciable": "Highly detrimental", "Calculer tout le modèle": "Design the whole model",
  "Envoyer à la synthèse": "Send to summary", "Exporter en Excel": "Export to Excel", "Plans de ferraillage (DXF)": "Reinforcement drawings (DXF)",
  "Résultats": "Results", "Lisez le modèle, puis lancez le calcul : chaque élément est dimensionné et vérifié.": "Read the model, then run the design: every member is sized and checked.",
  "éléments": "members", "vérifiés": "verified", "à revoir": "to review", "incomplets": "incomplete", "À revoir seulement": "To review only",
  "Élément": "Member", "Section": "Section", "Ferraillage": "Reinforcement", "État": "Status", "Vérifié": "Verified", "À revoir": "To review",
  "Incomplet": "Incomplete", "Erreur": "Error", "Non vérifié": "Not verified",
  "Aucun élément à revoir dans cette famille.": "No member to review in this group.", "Tout le modèle": "Whole model",
  "Création du classeur…": "Creating the workbook…", "Dessin des plans…": "Drawing…", "Classeur enregistré dans": "Workbook saved in",
  "Portée (m)": "Span (m)", "L × e": "L × t", "A × B (m)": "A × B (m)", "Acier X / Y": "Steel X / Y",
  // en-têtes et libellés de formulaires
  "Données": "Input", "Résultat": "Result", "Calculer": "Calculate", "Ajouter à la synthèse": "Add to summary",
  "Saisissez les données puis lancez le calcul.": "Enter the input, then run the calculation.", "Calcul en cours…": "Calculating…",
  "BAEL 91 rév. 99 — B.8.4,1 compression centrée (Nu,lim = α·[Br·fc28/0,9γb + A·fe/γs]) + flexion composée numérique":
    "BAEL 91 rev. 99 — B.8.4,1 axial compression (Nu,lim = α·[Br·fc28/0.9γb + A·fe/γs]) + numerical combined bending",
  "lf — longueur de flambement (m)": "lf — buckling length (m)", "Nu — effort normal ELU (kN)": "Nu — ULS axial force (kN)",
  "Enrobage (mm)": "Concrete cover (mm)",
  "BAEL 91 rév. 99 — flexion simple ELU (diagramme rectangulaire 0,8 yu) + ELS (n=15) + effort tranchant":
    "BAEL 91 rev. 99 — ULS simple bending (rectangular block 0.8 yu) + SLS (n = 15) + shear",
  "Mu (kN.m)": "Mu (kN.m)", "Vu (kN)": "Vu (kN)", "Ms — moment de service ELS (kN.m)": "Ms — SLS service moment (kN.m)",
  "Peu préjudiciable (σst ≤ 2/3 fe)": "Non-detrimental (σst ≤ 2/3 fe)", "Préjudiciable (A.4.5,33)": "Detrimental (A.4.5,33)",
  "Très préjudiciable (A.4.5,34)": "Highly detrimental (A.4.5,34)", "Semelles Isolées": "Pad Footings", "Semelles Filantes": "Strip Footings",
  "BAEL/BE — méthode des bielles (semelle rigide, h ≥ (A−a)/4) — As = Nu·(A−a)/(8·d·σs)": "BAEL — strut-and-tie method (rigid footing, h ≥ (A−a)/4) — As = Nu·(A−a)/(8·d·σs)",
  "BAEL/BE — méthode des bielles (semelle rigide, h ≥ (A−a)/4) — As = Nu·(A−a)/(8·d·σs) — par mètre linéaire": "BAEL — strut-and-tie method (rigid footing, h ≥ (A−a)/4) — As = Nu·(A−a)/(8·d·σs) — per linear metre",
  "Ns — effort service (kN)": "Ns — service axial force (kN)", "Enrobage des poteaux (mm)": "Column cover (mm)", "Enrobage des poutres (mm)": "Beam cover (mm)", "Enrobage des semelles (mm)": "Footing cover (mm)",
  "Poteau/voile a (cm)": "Column/wall a (cm)", "Poteau/voile b (cm)": "Column/wall b (cm)", "σsol admissible (bar)": "Allowable soil pressure (bar)",
  "Voiles de Contreventement": "Shear Walls",
  "BAEL B.8.4 / pratique BET — σ = N/(e·L) ± 6M/(e·L²) ; rive dimensionnée si section partiellement comprimée":
    "BAEL B.8.4 / office practice — σ = N/(t·L) ± 6M/(t·L²); boundary zones designed if the section is partly in tension",
  "L — longueur du voile (m)": "L — wall length (m)", "ép. (cm)": "thickness (cm)", "N — effort normal ELU (kN)": "N — ULS axial force (kN)",
  "V — effort tranchant ELU (kN)": "V — ULS shear force (kN)", "Vérification Sismique": "Seismic Check",
  "RPS 2000 — version 2011 · approche statique équivalente (F = υ·S·D·I·W/K, eq. 6.1)": "RPS 2000 — 2011 version · equivalent static method (F = υ·S·D·I·W/K, eq. 6.1)",
  "Modèle Robot": "Robot model", "Charger le modèle Robot": "Load the Robot model", "Données sismiques": "Seismic input",
  "H — hauteur totale (m)": "H — total height (m)", "L — longueur contreventement (m)": "L — bracing length (m)",
  "G — charges permanentes (kN)": "G — dead loads (kN)", "Q — charges d'exploitation (kN)": "Q — imposed loads (kN)", "Usage (ψ)": "Occupancy (ψ)",
  "Habitation / administratif (ψ=0.20)": "Residential / offices (ψ = 0.20)", "Usage périodique public (ψ=0.30)": "Periodic public use (ψ = 0.30)",
  "Restaurants / salles de classe (ψ=0.40)": "Restaurants / classrooms (ψ = 0.40)", "Longue durée — entrepôts… (ψ=1.00)": "Long-term — storage… (ψ = 1.00)",
  "Zone de vitesse υ (Tableau 5.1)": "Velocity zone υ (Table 5.1)", "Rapport Za / Zv (Fig. 5.3 vs Fig. 5.2)": "Za / Zv ratio (Fig. 5.3 vs Fig. 5.2)",
  "Site (Tableau 5.2)": "Site (Table 5.2)", "S1 — Rocher / sol ferme < 30 m (S=1.0)": "S1 — Rock / firm soil < 30 m (S = 1.0)",
  "S2 — Sol ferme ≥ 30 m / meuble < 30 m (S=1.2)": "S2 — Firm soil ≥ 30 m / loose < 30 m (S = 1.2)",
  "S3 — Sol meuble ≥ 15 m / mou < 10 m (S=1.4)": "S3 — Loose soil ≥ 15 m / soft < 10 m (S = 1.4)", "S4 — Sol mou ≥ 10 m (S=1.8)": "S4 — Soft soil ≥ 10 m (S = 1.8)",
  "S5 — Conditions spéciales (à justifier)": "S5 — Special conditions (to be justified)", "Classe (Tableau 3.1)": "Class (Table 3.1)",
  "Classe I — bâtiments stratégiques / grande importance (I=1.3)": "Class I — strategic / high-importance buildings (I = 1.3)",
  "Classe II — grand public (I=1.2)": "Class II — public buildings (I = 1.2)", "Classe III — bâtiments ordinaires (I=1.0)": "Class III — ordinary buildings (I = 1.0)",
  "Système de contreventement (Tableau 3.3)": "Lateral system (Table 3.3)", "Portiques en béton armé": "RC frames", "Voile + Portique": "Wall + frame",
  "Voiles couplés": "Coupled walls", "Acier — portiques à nœuds rigides": "Steel — moment frames", "Ossature contreventée (acier)": "Braced frame (steel)",
  "Ductilité": "Ductility", "ND1 — faible ductilité": "ND1 — low ductility", "ND2 — ductilité moyenne": "ND2 — medium ductility",
  "ND3 — grande ductilité": "ND3 — high ductility", "Évaluation de T": "Period T", "T manuelle (Robot)": "Manual T (Robot)",
  "T manuelle (s) — si « manuelle »": "Manual T (s) — if “manual”", "Amortissement (%)": "Damping (%)", "Calculer la force sismique": "Calculate the seismic force",
  "Répartition verticale": "Vertical distribution", "Acrotère": "Parapet", "Masse participante (%)": "Participating mass (%)",
  "T ≤ 2 s et H ≤ 60 m : OK": "T ≤ 2 s and H ≤ 60 m: OK",
  "Approche statique équivalente applicable si bâtiment régulier (art. 3.2/4.3).": "Equivalent static method applies to regular buildings (art. 3.2/4.3).",
  "Si analyse modale faite : V_modal ≥ 0,90 × V_SE (art. 6.4.1).": "If a modal analysis is run: V_modal ≥ 0.90 × V_SE (art. 6.4.1).",
  "Modèle SIMULÉ (Robot non piloté). Pour un modèle réel : lancer Robot, ouvrir le projet, puis relire le modèle.": "SIMULATED model (Robot not connected). For a real model: start Robot, open the project, then read it again.",
  "Chargez le modèle Robot ou saisissez les données, puis calculez la force sismique.": "Load the Robot model or enter the input, then calculate the seismic force.",
  // synthèse, bureau, aperçu
  "Synthèse de Calcul": "Calculation Summary", "Note de calcul HTML (page de garde, références BAEL/RPS, calculs, audit arithmétique) + plan DXF A3":
    "HTML calculation report (cover page, BAEL/RPS references, calculations, arithmetic audit) + A3 DXF drawing",
  "Client": "Client", "Site": "Site", "Charger l'exemple R+4": "Load the G+4 example", "Éléments collectés": "Collected members",
  "Générer la note de calcul": "Generate the calculation report", "Enregistrer la note (HTML)": "Save the report (HTML)", "Exporter la note en Word (.docx)": "Export the report to Word (.docx)",
  "Générer le dossier de plans DXF": "Generate the DXF drawing set",
  "Générer le plan DXF (semelles)": "Generate the DXF drawing (footings)", "Télécharger le DXF": "Download the DXF", "Aperçu": "Preview",
  "La note assemble la page de garde, les références normatives, les hypothèses, le modèle Robot, la vérification sismique, chaque élément calculé, un audit arithmétique ligne à ligne et les alertes.":
    "The report assembles the cover page, code references, assumptions, the Robot model, the seismic check, every designed member, a line-by-line arithmetic audit and warnings.",
  "Aucun élément pour l’instant. Calculez un élément, puis « Ajouter à la synthèse ». Ou chargez l’exemple R+4.": "No member yet. Design a member, then “Add to summary”. Or load the G+4 example.",
  "Génération de la note de calcul…": "Generating the calculation report…", "Enregistrement de la note…": "Saving the report…", "Génération du plan DXF…": "Generating the DXF drawing…",
  "Note de calcul affichée. Bouton « Imprimer / PDF » pour l'enregistrer en PDF.": "Calculation report shown. Use “Print / PDF” to save it as PDF.",
  "Plan DXF généré (calques AXES/COFFRAGE/ACIER_LONG/CADRES/COTATION/CARTOUCHE).": "DXF drawing generated (layers AXES/COFFRAGE/ACIER_LONG/CADRES/COTATION/CARTOUCHE).",
  "Exemple chargé : modèle Robot (simulation), sismique, 1 poteau, 1 poutre, 1 semelle et 1 voile. Générez la note ; le dossier de plans DXF se fait depuis Projet Robot.":
    "Example loaded: Robot model (simulation), seismic, 1 column, 1 beam, 1 footing and 1 wall. Generate the report; the DXF drawing set is made from Robot Project.",
  "Exemple chargé.": "Example loaded.", "Annuler": "Undo", "Modèle lu.": "Model read.", "Données enregistrées.": "Details saved.",
  "Données modifiées : relancez le calcul.": "Input changed: run the calculation again.", "Voir les résultats": "See the results",
  "Classeur Excel prêt.": "Excel workbook ready.", "Plans DXF prêts.": "DXF drawings ready.", "Note Word prête.": "Word report ready.",
  "L'exemple remplace les éléments de la synthèse.": "The example replaces the members in the summary.",
  "Familles d'éléments": "Member families", "Niveau supérieur des fûts": "Top level of the pedestals",
  "Poutres du niveau fondation": "Foundation-level beams", "Appuis": "Supports", "Travées": "Spans",
  "Glisser : tourner · Maj + glisser : déplacer · Molette : zoom · Double-clic : recentrer · Clavier : flèches, + et −":
    "Drag: rotate · Shift + drag: pan · Wheel: zoom · Double-click: recentre · Keyboard: arrows, + and −",
  "Données de votre bureau": "Your Office Details", "reprises sur la page de garde de la note de calcul et dans le cartouche DXF": "shown on the report cover page and in the DXF title block",
  "Identité": "Identity", "Nom du bureau": "Office name", "Adresse": "Address", "Téléphone": "Phone", "Email": "Email",
  "Ingénieur chargé du projet": "Engineer in charge", "Enregistrer": "Save", "Ces données sont enregistrées dans": "These details are stored in",
  ". Les champs « logo » et « cachet » peuvent être ajoutés au format base64 (clés logo_base64 / cachet_base64).": ". “Logo” and “stamp” can be added in base64 (keys logo_base64 / cachet_base64).",
  "Modifiez les valeurs puis enregistrez.": "Edit the values, then save.", "enregistrement…": "saving…",
  "Données enregistrées. Elles apparaîtront dans la prochaine note de calcul et le prochain plan DXF.": "Details saved. They will appear in the next report and DXF drawing.",
  "Note de calcul": "Calculation report", "Imprimer / PDF": "Print / PDF", "Fermer": "Close", "Note + plan DXF": "Report + DXF drawing",
  "Page de garde et cartouche": "Cover page and title block", "Méthode des bielles": "Strut-and-tie method", "BAEL 91 · flexion simple": "BAEL 91 · simple bending",
  "Exemple — immeuble R+4": "Example — G+4 building",
  "Exemple de démonstration — immeuble R+4": "Demonstration example — G+4 building", "Démonstration": "Demonstration", "Détail brut (JSON)": "Raw detail (JSON)",
  // résultats
  "λ (lf/i)": "λ (lf/i)", "Rapport Nu/Nu,lim": "Nu/Nu,lim ratio", "As calc.": "As req.", "MRd (flexion composée)": "MRd (combined bending)",
  "Taux util. moment": "Moment utilisation", "As calc. (cm²)": "As req. (cm²)", "As retenue (cm²)": "As provided (cm²)", "σst OK ?": "σst OK?",
  "At (cm²/m)": "Asw (cm²/m)", "Poids (T)": "Weight (t)", "Acier X": "Steel X", "Acier Y": "Steel Y", "Poinçonnement": "Punching shear",
  "As par mètre linéaire": "As per linear metre", "Mode": "Mode", "Compression OK ?": "Compression OK?", "As rive (cm²)": "As boundary (cm²)",
  "As vert. min (cm²/m)": "As vert. min (cm²/m)", "As horiz. min (cm²/m)": "As horiz. min (cm²/m)", "F — effort à la base (kN)": "F — base shear (kN)",
  "ω (modes supérieurs)": "ω (higher modes)", "OUI": "YES", "NON": "NO", "NON VÉRIFIÉ": "NOT VERIFIED",
  "section entièrement comprimée": "section fully in compression", "section partiellement comprimée — aciers de rive dimensionnés": "section partly in tension — boundary steel designed",
  "λ > 35 : ne retenir que les armatures augmentant la rigidité (les plus éloignées du plan de flambement).": "λ > 35: count only the bars that increase stiffness (furthest from the buckling plane).",
  "Voile : vérifier aussi effort tranchant RPS (art. 7.2.2.2 — ω) et dispositions ND2/ND3 (zones critiques, art. 7.3.1).": "Wall: also check RPS shear (art. 7.2.2.2 — ω) and ND2/ND3 detailing (critical zones, art. 7.3.1).",
  "Contrainte de service en traction sous la semelle : risque de soulèvement — justification spéciale requise.": "Tension under the footing at service: uplift risk — special justification required.",
  "Poinçonnement non vérifié : augmenter H ou fc28.": "Punching shear not verified: increase H or fc28.",
  // conseils des verdicts (mode Guidé)
  "Augmentez la section ou fc28.": "Increase the section or fc28.",
  "Agrandissez la section : l'acier nécessaire dépasse 5 % du béton.": "Enlarge the section: the steel needed exceeds 5% of the concrete.",
  "Réduisez la longueur de flambement ou augmentez la section.": "Reduce the buckling length or increase the section.",
  "Augmentez la section ou réduisez les moments.": "Increase the section or reduce the moments.",
  "Augmentez la hauteur ou la section d'acier (contrainte de service de l'acier dépassée).": "Increase the depth or the steel area (steel service stress exceeded).",
  "Augmentez la largeur ou la hauteur (cisaillement trop élevé).": "Increase the width or depth (shear too high).",
  "Augmentez la hauteur pour éviter les aciers comprimés.": "Increase the depth to avoid compression steel.",
  "Augmentez l'épaisseur H ou fc28 (poinçonnement).": "Increase the thickness H or fc28 (punching shear).",
  "Agrandissez la semelle ou recentrez la charge (soulèvement).": "Enlarge the footing or centre the load (uplift).",
  "Augmentez l'épaisseur ou fc28 (compression trop élevée).": "Increase the thickness or fc28 (compression too high).",
  "Augmentez l'épaisseur (cisaillement trop élevé).": "Increase the thickness (shear too high).",
  // fondations, vue 3D, planchers, dalles et balcons
  "Détails de ferraillage dans le DXF": "Reinforcement details in the DXF",
  "Un par type (dossier d’exécution, éléments identiques regroupés)": "One per type (construction set, identical members grouped)",
  "Un par élément (chaque poteau, poutre, voile dessiné)": "One per member (every column, beam and wall drawn)",
  "Planchers : G = 6.5 kN/m², Q = 1.5 kN/m² ; terrasse : G = 7.0, Q = 1.0 kN/m².": "Floors: G = 6.5 kN/m², Q = 1.5 kN/m²; roof: G = 7.0, Q = 1.0 kN/m².",
  "Fondations": "Foundations",
  "Fondation": "Foundation",
  "Fûts de poteaux — niveau supérieur": "Column stubs — top level",
  "Le poteau part de l'appui du modèle : le fût, de la semelle à ce niveau, n'est pas modélisé ; sa hauteur dépend du niveau d'assise des semelles (rapport géotechnique).": "The column starts at the model support: the stub, from the footing up to this level, is not modelled; its height depends on the footing bearing level (geotechnical report).",
  "Semelle": "Footing",
  "Section du fût (cm)": "Stub section (cm)",
  "Dessus semelle (m)": "Top of footing (m)",
  "N.S. fût (m)": "Stub top level (m)",
  "Hauteur (m)": "Height (m)",
  "selon assise": "depends on bearing level",
  "non modélisé": "not modelled",
  "Cotes : Z du modèle Robot (±0,00 = Z 0). Elles figurent sur le plan de fondation, les coupes des semelles et la coupe du dallage.": "Levels: Z of the Robot model (±0.00 = Z 0). They appear on the foundation plan, the footing sections and the ground slab section.",
  "Aucune semelle positionnée : les fûts ne peuvent pas être repérés pour ce modèle.": "No footing has a position: the stubs cannot be located for this model.",
  "Longrines, chaînages et poutres du niveau fondation": "Ground beams, tie beams and beams at foundation level",
  "Aucune poutre au niveau des fondations dans ce modèle.": "No beam at foundation level in this model.",
  "Catégorie": "Category",
  "Motif": "Reason",
  "Longrine": "Ground beam",
  "Chaînage": "Tie beam",
  "Dalles pleines de fondation": "Solid foundation slabs",
  "Calculées comme des dalles pleines portées par les longrines de leur contour (BAEL A.8.2) ; le sol n'est pas compté comme appui. Un dallage « sur terre-plein » est dessiné mais pas justifié par l'application. Saisissez les charges g (revêtements, hors poids propre) et q.": "Designed as solid slabs carried by the ground beams around them (BAEL A.8.2); the soil is not counted as a support. A slab “on grade” is drawn but not justified by the application. Enter the loads g (finishes, excluding self-weight) and q.",
  "Dalle": "Slab",
  "Appui": "Support",
  "Armature": "Reinforcement",
  "portée (longrines)": "suspended (ground beams)",
  "sur terre-plein": "on grade",
  "barres du calcul": "designed bars",
  "treillis soudé": "welded mesh",
  "Diamètre du treillis (mm)": "Mesh wire diameter (mm)",
  "Maille (cm)": "Mesh spacing (cm)",
  "ajoutée": "added",
  "Aucune dalle au niveau du plancher bas dans le modèle. Ajoutez-en une ci-dessous.": "No slab at the lowest floor level in the model. Add one below.",
  "Ajouter une dalle entre les files": "Add a slab between grid lines",
  "de": "from",
  "et de": "and from",
  "à": "to",
  "Ajouter la dalle": "Add the slab",
  "Pas de trame lue dans ce modèle : la position d'une dalle ajoutée ne peut pas être définie.": "No grid read from this model: the position of an added slab cannot be defined.",
  "Choisissez deux files différentes dans chaque direction.": "Choose two different grid lines in each direction.",
  "Saisissez l'épaisseur de la dalle (cm).": "Enter the slab thickness (cm).",
  "Couches sous la dalle (coupe du dallage)": "Layers under the slab (ground slab section)",
  "Une couche par ligne, de haut en bas : désignation ; épaisseur (cm). Laissez vide si rien n'est défini.": "One layer per line, from top to bottom: name ; thickness (cm). Leave empty if nothing is defined.",
  "Béton de propreté ; 5\nFilm polyane\nHérisson ; 20": "Blinding concrete ; 5\nPolythene sheet\nHardcore ; 20",
  "relie deux semelles au niveau des fondations": "links two footings at foundation level",
  "porte un panneau de dalle du plancher bas": "carries a slab panel of the lowest floor",
  "au niveau des fondations, ne relie pas deux semelles et ne porte aucun panneau de dalle (à confirmer)": "at foundation level, does not link two footings and carries no slab panel (to be confirmed)",
  "au niveau des fondations, ne relie pas deux semelles et aucune dalle modélisée au plancher bas (à confirmer)": "at foundation level, does not link two footings and no slab is modelled at the lowest floor (to be confirmed)",
  "aucun panneau de dalle modélisé à ce niveau : poutre par défaut": "no slab panel modelled at this level: beam by default",
  "porte un panneau de dalle": "carries a slab panel",
  "ne porte aucun des panneaux de dalle modélisés à ce niveau": "carries none of the slab panels modelled at this level",
  "Vue 3D du modèle": "3D view of the model",
  "Vue 3D": "3D view",
  "Face": "Front",
  "Côté": "Side",
  "Dessus": "Top",
  "Dalles": "Slabs",
  "Autres": "Others",
  "Jusqu'au niveau": "Up to level",
  "vérifié": "verified",
  "à revoir / erreur": "to review / error",
  "incomplet": "incomplete",
  "chaînages": "tie beams",
  "longrines": "ground beams",
  "poteaux": "columns",
  "poutres": "beams",
  "voiles": "walls",
  "dalles": "slabs",
  "semelles": "footings",
  "autres": "others",
  "Note de calcul HTML (page de garde, références BAEL/RPS, calculs, audit arithmétique) + dossier de plans DXF": "HTML calculation report (cover page, BAEL/RPS references, calculations, arithmetic audit) + DXF drawing set",
  "hourdis, poutrelles en T et dalle de compression (BAEL B.6.2 : méthode forfaitaire ou de Caquot ; B.6.8,42 : treillis et flèche)": "hollow blocks, T-ribs and topping slab (BAEL B.6.2: simplified or Caquot method; B.6.8,42: mesh and deflection)",
  "Plancher": "Floor",
  "Repère": "Mark",
  "Portées des poutrelles, de gauche à droite (m)": "Rib spans, from left to right (m)",
  "Portées libres des poutrelles entre nus des poutres porteuses, séparées par « ; ». Une seule valeur : travée isostatique.": "Clear rib spans between faces of the supporting beams, separated by “;”. A single value: simply supported span.",
  "Hauteur du hourdis (cm)": "Block height (cm)",
  "Hauteur du corps creux : 16 pour un plancher 16+4, 20 pour un 20+5.": "Hollow-block height: 16 for a 16+4 floor, 20 for a 20+5.",
  "Dalle de compression h0 (cm)": "Topping slab h0 (cm)",
  "Épaisseur de la dalle de compression coulée sur les hourdis.": "Thickness of the topping slab cast on the blocks.",
  "Largeur de la nervure b0 (cm)": "Rib width b0 (cm)",
  "Largeur de la nervure de la poutrelle, d'après le fabricant ou le coffrage.": "Width of the rib, from the manufacturer or the formwork.",
  "Entraxe des poutrelles (cm)": "Rib spacing (cm)",
  "Distance entre axes de deux poutrelles voisines, fixée par la largeur du hourdis.": "Centre-to-centre distance of two adjacent ribs, set by the block width.",
  "Poids propre du plancher (kN/m²)": "Floor self-weight (kN/m²)",
  "Poids propre du plancher fini (hourdis + poutrelles + dalle de compression), donné par le fabricant des hourdis.": "Self-weight of the completed floor (blocks + ribs + topping slab), given by the block manufacturer.",
  "Revêtement, enduit, cloisons (kN/m²)": "Finishes, plaster, partitions (kN/m²)",
  "Revêtement, chape, enduit sous plafond et cloisons ; le poids propre du plancher est saisi à part.": "Finishes, screed, ceiling plaster and partitions; the floor self-weight is entered separately.",
  "Q — exploitation (kN/m²)": "Q — imposed load (kN/m²)",
  "Habitation 1,5 ; bureaux 2,5 ; escaliers et circulations 2,5 kN/m² (NF P 06-001).": "Housing 1.5; offices 2.5; stairs and corridors 2.5 kN/m² (NF P 06-001).",
  "Poutrelles": "Ribs",
  "Coulées en place": "Cast in place",
  "Préfabriquées (reprise de bétonnage)": "Precast (construction joint)",
  "Préfabriquées : reprise de bétonnage entre poutrelle et dalle de compression, les étriers sont calculés avec k = 0.": "Precast: construction joint between rib and topping slab, the links are designed with k = 0.",
  "Calculer le plancher": "Design the floor",
  "Résultat — plancher": "Result — floor",
  "Méthode des moments": "Moment method",
  "forfaitaire": "simplified",
  "isostatique": "simply supported",
  "Caquot minorée": "reduced Caquot",
  "Caquot": "Caquot",
  "pu / ps par poutrelle (kN/m)": "pu / ps per rib (kN/m)",
  "Dalle de compression": "Topping slab",
  "Travée": "Span",
  "Aciers bas": "Bottom bars",
  "Étriers": "Links",
  "Flèche Δft / adm.": "Deflection Δft / allow.",
  "dispensée": "not required",
  "Chapeaux": "Top bars",
  "Longueur (m)": "Length (m)",
  "rive": "edge",
  "Poids propre du plancher saisi d'après la documentation du fabricant des hourdis.": "Floor self-weight entered from the block manufacturer's documentation.",
  "Moments ELS pris proportionnels aux moments ELU (ps / pu).": "SLS moments taken proportional to the ULS moments (ps / pu).",
  "Poutrelle coulée en place : k = 1 dans le calcul des étriers.": "Rib cast in place: k = 1 in the link design.",
  "Poutrelle préfabriquée : reprise de bétonnage, k = 0 dans le calcul des étriers.": "Precast rib: construction joint, k = 0 in the link design.",
  "Entraxe > 80 cm : hors du domaine de B.6.8,423 ; la dalle de compression doit être calculée.": "Spacing > 80 cm: outside the scope of B.6.8,423; the topping slab must be designed.",
  "dalle pleine sur appuis continus (BAEL A.8.2, Annexe E3) ; balcon en porte-à-faux, aciers principaux en nappe supérieure": "solid slab on continuous supports (BAEL A.8.2, Annex E3); cantilever balcony, main bars in the top layer",
  "lx — petite portée (m)": "lx — short span (m)",
  "Petite portée du panneau, entre nus des poutres ou voiles qui le portent.": "Short span of the panel, between faces of the supporting beams or walls.",
  "ly — grande portée (m)": "ly — long span (m)",
  "Grande portée du panneau. Si lx/ly < 0,4, la dalle ne porte que dans le sens lx.": "Long span of the panel. If lx/ly < 0.4, the slab spans in the lx direction only.",
  "h — épaisseur (cm)": "h — thickness (cm)",
  "Épaisseur. Pré-dimensionnement courant : lx/40 à lx/35 (panneau continu), lx/30 (isolé), 16 cm au moins entre logements.": "Thickness. Usual preliminary sizing: lx/40 to lx/35 (continuous panel), lx/30 (single panel), at least 16 cm between dwellings.",
  "Charges permanentes hors poids propre (kN/m²)": "Permanent loads excluding self-weight (kN/m²)",
  "Revêtement, chape, enduit et cloisons ; le poids propre (25 kN/m³ × h) est ajouté automatiquement.": "Finishes, screed, plaster and partitions; the self-weight (25 kN/m³ × h) is added automatically.",
  "Rive : panneau en bord de plancher. Intermédiaire : panneau entouré d'autres panneaux.": "Edge: panel at the floor edge. Interior: panel surrounded by other panels.",
  "Peu préjudiciable (intérieur)": "Not detrimental (indoors)",
  "Préjudiciable (extérieur)": "Detrimental (outdoors)",
  "Très préjudiciable (milieu agressif)": "Highly detrimental (aggressive environment)",
  "l — porte-à-faux (m)": "l — cantilever (m)",
  "Longueur en console, du nu de la poutre ou du voile d'appui jusqu'au bord libre.": "Cantilever length, from the face of the supporting beam or wall to the free edge.",
  "h — épaisseur à l'encastrement (cm)": "h — thickness at the fixed end (cm)",
  "Épaisseur à l'encastrement. Pré-dimensionnement courant : au moins l/10.": "Thickness at the fixed end. Usual preliminary sizing: at least l/10.",
  "Revêtement, forme de pente, étanchéité (kN/m²)": "Finishes, screed to falls, waterproofing (kN/m²)",
  "Revêtement, forme de pente et étanchéité ; le poids propre est ajouté automatiquement.": "Finishes, screed to falls and waterproofing; the self-weight is added automatically.",
  "Balcons : 3,5 kN/m² (NF P 06-001).": "Balconies: 3.5 kN/m² (NF P 06-001).",
  "Garde-corps ou acrotère en bout (kN/m)": "Railing or parapet at the tip (kN/m)",
  "Poids du garde-corps, de l'acrotère ou du muret au bord libre. Un mur maçonné en bout pèse beaucoup : ne l'oubliez pas.": "Weight of the railing, parapet or low wall at the free edge. A masonry wall at the tip is heavy: do not forget it.",
  "Poussée sur la main courante (kN/m)": "Thrust on the handrail (kN/m)",
  "Poussée horizontale des personnes sur la main courante (à prendre selon l'usage).": "Horizontal thrust of people on the handrail (depends on the use).",
  "Hauteur de la main courante (m)": "Handrail height (m)",
  "Portée": "Span",
  "Travée, sens x": "Span, x direction",
  "Travée, sens y": "Span, y direction",
  "Mu / Ms à l’encastrement (kN·m/m)": "Mu / Ms at the fixed end (kN·m/m)",
  "Répartition": "Distribution bars",
  "Nappe inférieure": "Bottom layer",
  "Chapeaux prolongés dans la dalle (m)": "Top bars extended into the slab (m)",
  "τu > 0,05 fc28 : armatures d'effort tranchant nécessaires ou épaisseur à augmenter (A.5.2,2).": "τu > 0.05 fc28: shear reinforcement needed, or increase the thickness (A.5.2,2).",
  "Aucune nappe supérieure HA à Ø ≤ h/10 et e ≤ espacement maximal ne suffit : augmentez l'épaisseur.": "No top layer of HA bars with Ø ≤ h/10 and spacing ≤ maximum is enough: increase the thickness.",
  "μ > μlim : augmentez l'épaisseur du balcon.": "μ > μlim: increase the balcony thickness.",
  "σbc > 0,6 fc28 à l'ELS : augmentez l'épaisseur.": "σbc > 0.6 fc28 at SLS: increase the thickness.",
  "Moments ELS pris proportionnels aux moments ELU (coefficients μ à ν = 0) : approché, à vérifier.": "SLS moments taken proportional to the ULS moments (μ coefficients at ν = 0): approximate, to be checked.",
  "Panneau rectangulaire uniformément chargé, sans ouverture ni charge concentrée.": "Rectangular panel under uniform load, with no opening and no point load.",
  "Aciers principaux en nappe SUPÉRIEURE (zone tendue de la console) ; prévoir des distanciers pour les maintenir en place.": "Main bars in the TOP layer (tension zone of the cantilever); provide spacers to hold them in place.",
  "Sans dalle intérieure au même niveau (décaissé, trémie, escalier) : ancrer dans une poutre calculée en torsion.": "With no interior slab at the same level (step, opening, staircase): anchor into a beam designed for torsion.",
  "Bord libre : U de rive ; goutte d'eau ; pente ≥ 1 % vers l'extérieur et étanchéité relevée.": "Free edge: edge U-bars; drip groove; fall ≥ 1% outwards and upturned waterproofing.",
  "ex. Construction d'un immeuble R+3 à usage d'habitation": "e.g. Construction of a G+3 residential building",
  "ex. Maître d'ouvrage": "e.g. Building owner",
  "ex. R+1 à R+3": "e.g. R+1 to R+3",
}));

// aides et glossaire du mode Guidé
[
  [AIDE.fc, "Concrete strength at 28 days. Typical: 25 MPa (C25); 30 MPa for more heavily loaded members."],
  [AIDE.fe, "Steel yield strength: 500 MPa for the usual FeE500 bars, 400 for FeE400."],
  [AIDE.enrobage, "Distance from the face to the nearest bar: 30 mm indoors, 40 to 50 mm when damp or buried."],
  [AIDE['p-a'], "Section side. At least 25 cm in seismic zones (RPS 2011)."], [AIDE['p-b'], "Other section side. At least 25 cm in seismic zones (RPS 2011)."],
  [AIDE['p-lf'], "Buckling length: 0.7 × storey height for a column fixed at its base (BAEL B.8.3,31)."],
  [AIDE['p-nu'], "ULS design axial force (1.35 G + 1.5 Q), from Robot or a load take-down."],
  [AIDE['p-mx'], "ULS moment about the x axis. 0 for a concentric column."], [AIDE['p-my'], "ULS moment about the y axis. 0 for a concentric column."],
  [AIDE['pt-b'], "Beam width, often the column width. At least 20 cm (RPS 2011)."],
  [AIDE['pt-h'], "Total depth. Typical preliminary sizing: span / 12 to span / 10."],
  [AIDE['pt-mu'], "Maximum ULS mid-span bending moment."], [AIDE['pt-vu'], "Maximum ULS shear force, near the support."],
  [AIDE['pt-ms'], "Service (SLS) moment. Required: read from Robot (G + Q combination), it is not derived from Mu."],
  [AIDE.fis, "Detrimental for members exposed to weather; highly detrimental in aggressive environments (sea front, soil)."],
  [AIDE.ns, "Service axial force carried by the column (G + Q)."], [AIDE.nu, "ULS axial force (1.35 G + 1.5 Q). Required: it is not derived from Ns."],
  [AIDE.a, "Size of the column (or wall thickness) bearing on the footing."], [AIDE.b, "Other size of the column bearing on the footing."],
  [AIDE.sig, "Allowable soil pressure, from the geotechnical report. Typically 1.5 to 3 bar."],
  [AIDE.mx, "Moment at the column base; 0 if the load is concentric."],
  [AIDE['v-l'], "Wall length in plan."], [AIDE['v-ep'], "Thickness: at least 15 cm and he / 20 (RPS 2011)."],
  [AIDE['v-n'], "ULS axial force carried by the wall."], [AIDE['v-m'], "In-plane moment, mostly from earthquake."], [AIDE['v-v'], "In-plane shear force."],
  [AIDE['s-h'], "Total building height above the foundations."], [AIDE['s-l'], "Building length in the direction studied (formula 6.6)."],
  [AIDE['s-g'], "Total dead loads of the building (self-weight, finishes, partitions)."], [AIDE['s-q'], "Total imposed loads of the building."],
  [AIDE['s-usage'], "Sets ψ, the share of imposed loads counted in the seismic mass."],
  [AIDE['s-zv'], "Velocity zone of the municipality (RPS 2011 map, figure 5.2)."],
  [AIDE['s-rapport'], "Compares the municipality's acceleration and velocity zones (figures 5.2 and 5.3)."],
  [AIDE['s-site'], "Ground type under the building, from the geotechnical report."],
  [AIDE['s-classe'], "Building importance: class III for ordinary housing."],
  [AIDE['s-sys'], "System resisting the earthquake; it sets the behaviour factor K."],
  [AIDE['s-duc'], "Target ductility: ND1 for small buildings in low-seismicity zones."],
  [AIDE['s-tmeth'], "Period formula, or “manual T” to use the period computed by Robot."],
  [AIDE['s-tman'], "Fundamental period from Robot's modal analysis."], [AIDE['s-amort'], "5% for reinforced concrete."],
  [GLOSSAIRE['λ (lf/i)'], "Slenderness. Above 70, the BAEL simplified method no longer applies."],
  [GLOSSAIRE['α'], "Capacity reduction due to buckling."], [GLOSSAIRE['Nu,lim'], "Maximum axial force the column can carry with the chosen bars."],
  [GLOSSAIRE['Rapport Nu/Nu,lim'], "Share of capacity used: must stay at or below 1."], [GLOSSAIRE['As calc.'], "Required steel area."],
  [GLOSSAIRE['MRd (flexion composée)'], "Moments the section can carry under the axial force Nu, on each axis."],
  [GLOSSAIRE['Taux util. moment'], "Share of bending capacity used: must stay at or below 1."],
  [GLOSSAIRE['μ'], "Reduced moment. Above μlim, compression steel would be needed."],
  [GLOSSAIRE['μlim'], "Limit above which the section needs compression steel."],
  [GLOSSAIRE['Z (m)'], "Lever arm between tension steel and compressed concrete."], [GLOSSAIRE['σbc ELS (MPa)'], "Concrete compression at service."],
  [GLOSSAIRE['σst ELS (MPa)'], "Steel stress at service, limited according to cracking."], [GLOSSAIRE['σst OK ?'], "Does the steel stay below its service limit?"],
  [GLOSSAIRE['τu (MPa)'], "Shear stress, compared with its limit."], [GLOSSAIRE['At (cm²/m)'], "Link area per metre."],
  [GLOSSAIRE['σmax (bar)'], "Maximum pressure under the footing, to compare with the allowable soil pressure."],
  [GLOSSAIRE['σmin (bar)'], "Minimum pressure: if negative, the footing lifts on one side."],
  [GLOSSAIRE['Poinçonnement'], "The column must not punch through the footing."], [GLOSSAIRE['σmax (MPa)'], "Maximum compression in the wall."],
  [GLOSSAIRE['Compression OK ?'], "Does compression stay below 0.6 fc28?"], [GLOSSAIRE['As rive (cm²)'], "Bars concentrated at the wall ends."],
  [GLOSSAIRE.S, "Site coefficient (ground type)."], [GLOSSAIRE.I, "Building importance factor."],
  [GLOSSAIRE.K, "Behaviour factor: the structure's ability to dissipate energy."], [GLOSSAIRE.D, "Dynamic amplification factor, read from the RPS spectrum."],
  [GLOSSAIRE['T (s)'], "Fundamental period of the building."], [GLOSSAIRE['F — effort à la base (kN)'], "Total horizontal earthquake force, to distribute over the levels."],
].forEach(([fr, en]) => fr && EN.set(fr, en));
CONSEILS.forEach(([, fr], i) => EN.set(fr, [
  "Increase the column section or fc28.", "Enlarge the column: the steel needed exceeds 5% of the concrete.",
  "Reduce the buckling length or increase the section.", "Increase the section or reduce the load eccentricity.",
  "Increase the beam depth or the steel area.", "Increase the section width or depth.",
  "Increase the beam depth to avoid compression steel.", "Increase the footing thickness H or fc28.",
  "Enlarge the footing or centre the load.", "Increase the wall thickness or fc28.",
  "Complete the value in Robot (or in the model), then run the design again.", "Correct the value in Robot: it is outside the design range.",
][i]));

/* Nombres au format anglais : « 1 187 » → « 1,187 », « 0,57 » → « 0.57 ». */
function nombresEN(t) {
  return String(t)
    .replace(/([A-Z](?:\.\d+)+,\d+)|(\d),(\d)/g,                 // décimale : 0,57 → 0.57 ; un article (B.6.5,2) reste tel quel
      (m, article, a, b) => article ?? `${a}.${b}`)
    .replace(/(\d)[\u202f\u00a0 ](?=\d{3}(?!\d))/g, '$1,');      // milliers : 1 187 → 1,187
}
const tr = (t) => EN.get(t) ?? t;
const CHAMPS_EN = {
  'a': 'a', 'b': 'b', 'lf': 'lf', 'Nu': 'Nu', 'Mx': 'Mx', 'My': 'My', 'fc28': 'fc28', 'fe': 'fe', 'Enrobage': 'Cover', 'h': 'h',
  'Mu': 'Mu', 'Vu': 'Vu', 'Ms service': 'Ms service', 'Ns': 'Ns', 'Poteau/voile a': 'Column/wall a', 'Poteau/voile b': 'Column/wall b',
  'σsol admissible': 'Allowable soil pressure', 'L': 'L', 'ép.': 'Thickness', 'N': 'N', 'M': 'M', 'V': 'V', 'H': 'H', 'G': 'G', 'Q': 'Q',
  'T manuelle': 'Manual T', 'Amortissement': 'Damping', 'Zone de vitesse υ': 'Velocity zone υ',
};
const MESSAGES_EN = [
  [/^est obligatoire$/, () => 'is required'], [/^doit être supérieur à (.+)$/, m => `must be greater than ${m[1]}`],
  [/^doit être au moins égal à (.+)$/, m => `must be at least ${m[1]}`], [/^doit être inférieur à (.+)$/, m => `must be less than ${m[1]}`],
  [/^doit être au plus égal à (.+)$/, m => `must be at most ${m[1]}`], [/^doit être un nombre entier$/, () => 'must be a whole number'],
  [/^doit être un nombre$/, () => 'must be a number'], [/^doit être un texte$/, () => 'must be text'],
];
function erreurChampEN(item) {
  for (const [re, f] of MESSAGES_EN) {
    const i = item.search(/ (est obligatoire|doit être .+)$/);
    if (i < 0) break;
    const lib = item.slice(0, i), msg = item.slice(i + 1), m = msg.match(re);
    if (m) return `${CHAMPS_EN[lib] ?? lib} ${f(m)}`;
  }
  return item;
}
const PROBLEMES_EN = [
  [/^taux d'utilisation en flexion composée = (.+) > 1( \(.+\))?$/, m => `combined bending utilisation = ${m[1]} > 1${m[2] ?? ''}`],
  [/^section insuffisante en flexion composée \(aucun moment repris sous Nu\)( \(.+\))?$/, m => `section too small in combined bending (no moment capacity under Nu)${m[1] ?? ''}`],
  [/^As = (.+) cm² > 5 % B = (.+) cm² : section trop petite$/, m => `As = ${m[1]} cm² > 5% B = ${m[2]} cm²: section too small`],
  [/^λ > 70 : méthode forfaitaire non applicable$/, () => 'λ > 70: simplified method not applicable'],
  [/^σst ELS dépassée$/, () => 'SLS σst exceeded'], [/^aciers comprimés nécessaires \(μ > μlim\)$/, () => 'compression steel needed (μ > μlim)'],
  [/^poinçonnement non vérifié$/, () => 'punching shear not verified'], [/^traction sous la semelle$/, () => 'tension under the footing'],
  [/^soulèvement : N = (.+) kN \(traction\)( \(.+\))?$/, m => `uplift: N = ${m[1]} kN (tension)${m[2] ?? ''}`],
  [/^orientation du poteau à confirmer : angle gamma illisible$/, () => 'column orientation to be confirmed: gamma angle unreadable'],
  [/^orientation du poteau à confirmer : angle gamma = (.+) dans Robot$/, m => `column orientation to be confirmed: gamma angle = ${m[1]} in Robot`],
  [/^Orientation : angle gamma illisible pour (.+) poteau\(x\) ; .+$/, m => `Orientation: gamma angle unreadable for ${m[1]} column(s); confirm in Robot which way the sections face on plan.`],
  [/^[Ss]igne de N : la compression est lue négative, .+$/, () => 'sign of N: compression is read as negative, contrary to the Robot convention; to be confirmed in the model'],
  [/^compression > 0,6 fc28$/, () => 'compression > 0.6 fc28'], [/^donnée manquante : (.+)$/, m => `missing input: ${m[1]}`],
  [/^le ferraillage ne tient pas compte du moment \((.+), (.+)\)$/, m => `the reinforcement does not account for the moment (${m[1]}, ${m[2]})`],
  [/^flexion déviée \(Mx et My non nuls\) : à justifier$/, () => 'biaxial bending (Mx and My both non-zero): to be justified'],
  [/^les aciers horizontaux ne tiennent pas compte de l'effort tranchant \((.+)\)$/, m => `the horizontal steel does not account for the shear force (${m[1]})`],
  [/^moment sur appui de (.+) kN·m : aciers supérieurs non calculés$/, m => `support moment of ${m[1]} kN·m: top steel not designed`],
  [/^Cas de charge non vérifiés : (.+)\. Tous les éléments restent .+$/, m => `Load cases not checked: ${m[1]}. Every element stays “to review” until they are taken into account.`],
  [/^cas de charge non vérifiés : (.+)$/, m => `load cases not checked: ${m[1]}`],
  [/^σmax = (.+) bar > σsol = (.+) bar$/, m => `σmax = ${m[1]} bar > σsoil = ${m[2]} bar`],
  [/^calcul impossible : (.+)$/, m => `calculation failed: ${m[1]}`],
];

const bas = (t) => t.replace(/^[A-Z](?=[a-z])/, c => c.toLowerCase());
const GOUVERNE_EN = { 'ELS (σst)': 'SLS (σst)', ELU: 'ULS' };
/* Phrases contenant des valeurs. */
const MOTIFS = [
  [/^Corrigez (?:le champ|les champs) : (.+)\.$/, m => `Fix ${m[1].includes(' ; ') ? 'these fields' : 'this field'}: ${m[1].split(' ; ').map(erreurChampEN).join('; ')}.`],
  [/^(.+) (est obligatoire|doit être .+)\.$/, m => `${erreurChampEN(`${m[1]} ${m[2]}`)}.`],
  [/^(Lecture du modèle impossible|Note de calcul impossible|Vérification impossible|Export Word impossible|Export impossible|Plans impossibles|Enregistrement impossible|Chargement de la démo impossible)\. (.+)$/,
    m => `${{ 'Lecture du modèle impossible': 'Could not read the model', 'Note de calcul impossible': 'Calculation report failed', 'Vérification impossible': 'Check failed', 'Export Word impossible': 'Word export failed', 'Export impossible': 'Export failed', 'Plans impossibles': 'Drawings failed', 'Enregistrement impossible': 'Could not save', 'Chargement de la démo impossible': 'Could not load the example' }[m[1]]}. ${traduire(m[2])}`],
  [/^Le moteur de calcul ne répond pas\. Relancez Bénayfacile, puis réessayez\.$/, () => 'The calculation engine is not responding. Restart Bénayfacile, then try again.'],
  [/^Erreur interne du service de calcul\. Le détail est dans le journal de Bénayfacile\.$/, () => 'Internal error in the calculation service. Details are in the Bénayfacile log.'],
  [/^Le poteau reçoit (.+) kN pour une capacité de (.+) kN(?: \((\d+) % utilisés\))?\. Ferraillage : (.+)\.$/,
    m => `The column carries ${m[1]} kN against a capacity of ${m[2]} kN${m[3] ? ` (${m[3]}% used)` : ''}. Reinforcement: ${traduire(m[4])}.`],
  [/^Aciers en partie basse : (.+)\. Cadres : (.+) cm² par mètre\.$/, m => `Bottom bars: ${m[1]}. Links: ${m[2]} cm² per metre.`],
  [/^Semelle de (.+) × (.+) m, épaisseur (.+) m\. Nappe X : (.+), nappe Y : (.+)\.$/, m => `Footing ${m[1]} × ${m[2]} m, ${m[3]} m thick. X layer: ${m[4]}, Y layer: ${m[5]}.`],
  [/^Compression maximale (.+) MPa(?:, aciers de rive (.+) cm²)?\.$/, m => `Maximum compression ${m[1]} MPa${m[2] ? `, boundary steel ${m[2]} cm²` : ''}.`],
  [/^Effort sismique à la base : (.+) kN(?:, soit (\d+) % du poids sismique)?\. Période T = (.+) s\.$/,
    m => `Seismic base shear: ${m[1]} kN${m[2] ? `, i.e. ${m[2]}% of the seismic weight` : ''}. Period T = ${m[3]} s.`],
  [/^Que faire : (.+)$/, m => `What to do: ${m[1].split(/(?<=\.) /).map(traduire).join(' ')}`],
  [/^Augmentez la section : sous cet effort normal, elle ne reprend plus aucun moment\.$/, () => 'Increase the section: under this axial force it carries no moment.'],
  [/^(\d+) HA(\d+) \((symétrique|barres d'angles)\)$/, m => `${m[1]} HA${m[2]} (${m[3] === 'symétrique' ? 'symmetrical' : 'corner bars'})`],
  [/^(.+) éléments prêts\. Lancez « Calculer tout le modèle »\.$/, m => `${m[1]} members ready. Run “Design the whole model”.`],
  [/^(\d+) à revoir$/, m => `${m[1]} to review`],
  [/^Service indisponible : (.+)$/, m => `Service unavailable: ${m[1]}`],
  [/^Élément ajouté à la synthèse \((.+)\)\.$/, m => `Member added to the summary (${m[1]}).`],
  [/^(\d+) éléments envoyés à la synthèse\.( Ils remplacent les éléments calculés un par un\.)?$/,
    m => `${m[1]} members sent to the summary.${m[2] ? ' They replace the members designed one by one.' : ''}`],
  [/^(\d+) éléments calculés : (\d+) vérifiés, (\d+) à revoir(?:, (\d+) incomplets)?\.$/,
    m => `${m[1]} members designed: ${m[2]} verified, ${m[3]} to review${m[4] ? `, ${m[4]} incomplete` : ''}.`],
  [/^Retiré : (.+)\.$/, m => `Removed: ${traduire(m[1])}.`],
  [/^Retirer (.+)$/, m => `Remove ${traduire(m[1])}`],
  [/^Vérification sismique ajoutée à la synthèse\.$/, () => 'Seismic check added to the summary.'],
  [/^Télécharger (.+?)(?: \((\d+) octets\))?$/, m => `Download ${m[1]}${m[2] ? ` (${m[2]} bytes)` : ''}`],
  [/^Note sauvegardée : (.+) \((\d+) octets\)\.$/, m => `Report saved: ${m[1]} (${m[2]} bytes).`],
  [/^(\d+) planches A1 — (.+) — (.+) éléments dessinés, (.+) kg d'acier\.$/,
    m => `${m[1]} A1 sheets — ${m[2].replace(/poteaux/, 'columns').replace(/poutres/, 'beams').replace(/semelles/, 'footings').replace(/voiles/, 'walls')} — ${m[3]} members drawn, ${m[4]} kg of steel.`],
  [/^(\d+) non dessinés \(à revoir\)\.$/, m => `${m[1]} not drawn (to review).`],
  [/^(Poteaux|Poutres|Semelles isolées|Semelles filantes|Voiles|Dalles|Balcons|Planchers) #(\d+)$/, m => `${tr(m[1])} #${m[2]}`],
  [/^H augmentée de (.+) m à (.+) m pour satisfaire le poinçonnement\.$/, m => `H increased from ${m[1]} m to ${m[2]} m to satisfy punching shear.`],
  [/^As = (.+) cm² > 5 % B = (.+) cm² \(BAEL A\.8\.1,22\) : section de béton insuffisante, augmenter a × b\.$/,
    m => `As = ${m[1]} cm² > 5% B = ${m[2]} cm² (BAEL A.8.1,22): concrete section too small, increase a × b.`],
  /* nombres seuls des tableaux : « 8,85 », « 8,4 / 8 mm » */
  [/^[−-]?\d+(?:,\d+)?(?: \/ \d+(?:,\d+)?)*(?: (?:mm|cm|m))?$/, m => m[0]],
  /* fondations, vue 3D, planchers, dalles et balcons */
  [/^(x_travee|y_travee|appuis) : (.+)$/, m => `${{ x_travee: 'x span', y_travee: 'y span', appuis: 'supports' }[m[1]]}: ${bas(traduire(m[2]))}`],
  [/^(Travée|Appui) (\d+) : (.+)$/, m => `${m[1] === 'Appui' ? 'Support' : 'Span'} ${m[2]}: ${traduire(m[3])}`],
  [/^aucune nappe HA à Ø ≤ h\/10 et e ≤ espacement maximal ne suffit ; augmentez l'épaisseur\.$/, () => 'no layer of HA bars with Ø ≤ h/10 and spacing ≤ maximum is enough; increase the thickness.'],
  [/^σbc > 0,6 fc28 à l'ELS ; augmentez l'épaisseur\.$/, () => 'σbc > 0.6 fc28 at SLS; increase the thickness.'],
  [/^μ > μlim, aciers comprimés nécessaires ; augmentez l'épaisseur\.$/, () => 'μ > μlim, compression steel needed; increase the thickness.'],
  [/^Flèche : condition de dispense non satisfaite \((.+?) : (.+)\) ; calculez la flèche \(B\.6\.5,2\) ou augmentez l'épaisseur\.$/,
    m => `Deflection: exemption condition not met (${m[1]}: ${m[2]}); calculate the deflection (B.6.5,2) or increase the thickness.`],
  [/^Flèche : h = (.+) cm, l\/10 = (.+) cm ; condition de dispense non satisfaite \(B\.6\.5,1 : (.+)\) ; calculez la flèche en bout de console ou augmentez l'épaisseur\.$/,
    m => `Deflection: h = ${m[1]} cm, l/10 = ${m[2]} cm; exemption condition not met (B.6.5,1: ${m[3]}); calculate the deflection at the cantilever tip or increase the thickness.`],
  [/^Prolonger les chapeaux dans la dalle intérieure d'au moins (.+) m \(max\(l, ls\), ls = (.+) m\) ; la dalle intérieure doit équilibrer le moment \(cas Q sur le balcon seul\)\.$/,
    m => `Extend the top bars at least ${m[1]} m into the interior slab (max(l, ls), ls = ${m[2]} m); the interior slab must balance the moment (case with Q on the balcony only).`],
  [/^Console encastrée sur toute sa largeur, bande de 1 m ; charges uniformes\.$/, () => 'Cantilever fixed over its full width, 1 m strip; uniform loads.'],
  [/^Flèche : conditions de dispense B\.6\.5,1 vérifiées ; si elles ne le sont pas, la flèche est à calculer\.$/, () => 'Deflection: exemption conditions B.6.5,1 checked; if they are not met, the deflection must be calculated.'],
  [/^aucun lit de 1 à 3 HA ≤ 16 ne loge dans la nervure ; augmentez b0 ou la hauteur\.$/, () => 'no layer of 1 to 3 HA ≤ 16 bars fits in the rib; increase b0 or the depth.'],
  [/^μ > μlim ; augmentez la hauteur du plancher\.$/, () => 'μ > μlim; increase the floor depth.'],
  [/^σbc > 0,6 fc28 à l'ELS ; augmentez la hauteur\.$/, () => 'σbc > 0.6 fc28 at SLS; increase the depth.'],
  [/^σst > σst,lim à l'ELS ; augmentez la section d'acier\.$/, () => 'σst > σst,lim at SLS; increase the steel area.'],
  [/^τu = (.+) MPa > (.+) MPa ; augmentez b0 ou la hauteur\.$/, m => `τu = ${m[1]} MPa > ${m[2]} MPa; increase b0 or the depth.`],
  [/^flèche Δft = (.+) mm > f admissible (.+) mm \((.+)\) ; augmentez la hauteur du plancher\.$/, m => `deflection Δft = ${m[1]} mm > allowable ${m[2]} mm (${m[3]}); increase the floor depth.`],
  [/^μ > μlim sur appui ; augmentez la hauteur ou élargissez la nervure\.$/, () => 'μ > μlim at the support; increase the depth or widen the rib.'],
  [/^σbc > 0,6 fc28 sur appui ; augmentez la hauteur\.$/, () => 'σbc > 0.6 fc28 at the support; increase the depth.'],
  [/^chapeaux à revoir\.$/, () => 'top bars to review.'],
  [/^Dalle de compression h0 = (.+) cm < (.+) cm\.$/, m => `Topping slab h0 = ${m[1]} cm < ${m[2]} cm.`],
  [/^Ø étriers (.+) mm > min\(h\/35 ; b0\/10\) = (.+) mm \((.+)\)\.$/, m => `Link Ø ${m[1]} mm > min(h/35; b0/10) = ${m[2]} mm (${m[3]}).`],
  [/^Poutrelle en T : nervure b0 = (.+) cm, table h0 = (.+) cm, entraxe (.+) cm \(valeurs saisies\)\.$/, m => `T-rib: web b0 = ${m[1]} cm, flange h0 = ${m[2]} cm, spacing ${m[3]} cm (values entered).`],
  [/^d estimé avec Ø longitudinal (.+) mm et étriers Ø(.+)\.$/, m => `d estimated with main bar Ø ${m[1]} mm and Ø${m[2]} links.`],
  [/^étriers Ø(.+) e=(.+)$/, m => `links Ø${m[1]} @ ${m[2]}`],
  [/^TS Ø(.+) maille (.+)$/, m => `mesh Ø${m[1]} @ ${m[2]}`],
  [/^(.+) \(h = (.+) cm\), poutrelles tous les (.+) cm$/, m => `${m[1]} (h = ${m[2]} cm), ribs every ${m[3]} cm`],
  [/^Plancher (.+), (\d+) travées? \(méthode (.+?)\)\. Aciers bas : (.+) ; dalle de compression : (.+)\.$/,
    m => `Floor ${m[1]}, ${m[2]} span${m[2] === '1' ? '' : 's'} (${tr(m[3])} method). Bottom bars: ${m[4].split(' / ').map(tr).join(' / ')}; topping slab: ${traduire(m[5])}.`],
  [/^Dalle portant dans (un seul sens|les deux sens)\. Travée x : (.+) ; travée y : (.+) ; chapeaux : (.+)\.$/,
    m => `Slab spanning in ${m[1] === 'un seul sens' ? 'one direction' : 'both directions'}. x span: ${tr(m[2])}; y span: ${tr(m[3])}; top bars: ${tr(m[4])}.`],
  [/^Moment d'encastrement (.+) kN·m\/m\. Aciers principaux en haut : (.+), prolongés de (.+) m dans la dalle intérieure\.$/,
    m => `Fixed-end moment ${m[1]} kN·m/m. Main top bars: ${tr(m[2])}, extended ${m[3]} m into the interior slab.`],
  [/^(un seul sens|deux sens) \((.+)\)$/, m => `${m[1] === 'deux sens' ? 'two-way' : 'one-way'} (${m[2]})`],
  [/^(HA.+|à revoir|—) \((.+) cm²\/m(?:, (.+))?\)$/, m => `${tr(m[1])} (${m[2]} cm²/m${m[3] ? `, ${GOUVERNE_EN[m[3]] ?? m[3]}` : ''})`],
  [/^Niveau supérieur des (\d+) fûts$/, m => `Top level of the ${m[1]} stubs`],
  [/^Fûts modélisés entre les semelles et le plancher bas \(z = (.+?) m\) : (.+)\.$/, m => `Stubs modelled between the footings and the lowest floor (z = ${m[1]} m): ${traduire(m[2])}.`],
  [/^(Le poteau part de l'appui .+\(rapport géotechnique\)\.) (.+)\.$/, m => `${tr(m[1])} Reason: ${traduire(m[2])}.`],
  [/^poutres du plancher bas \(z = (.+) m\) nommées longrines dans Robot$/, m => `the lowest floor beams (z = ${m[1]} m) are named ground beams in Robot`],
  [/^hauteur (.+) m sous le plancher bas, au plus la moitié de l'étage le plus bas \((.+) m\), sans voile$/, m => `height ${m[1]} m below the lowest floor, at most half of the lowest storey (${m[2]} m), with no wall`],
  [/^hauteur (.+) m sous le premier plancher, plus de la moitié de l'étage le plus bas \((.+) m\) : étage$/, m => `height ${m[1]} m below the first floor, more than half of the lowest storey (${m[2]} m): it is a storey`],
  [/^un seul plancher \(z = (.+) m\) : la zone de (.+) m sous ce plancher est un étage$/, m => `only one floor (z = ${m[1]} m): the ${m[2]} m zone below it is a storey`],
  [/^étage défini dans Robot au niveau des pieds \(z = (.+) m\) : la zone est un étage$/, m => `storey defined in Robot at the column bases (z = ${m[1]} m): the zone is a storey`],
  [/^voiles entre z = (.+) et (.+) m : niveau enterré traité comme un étage$/, m => `walls between z = ${m[1]} and ${m[2]} m: basement level treated as a storey`],
  [/^(\d+) poutre\(s\) · (\d+) longrine\(s\) · (\d+) chaînage\(s\) — catégories déduites .+$/,
    m => `${m[1]} beam(s) · ${m[2]} ground beam(s) · ${m[3]} tie beam(s) — categories deduced from the section name in Robot or from the position (a ground beam links two footings; a tie beam carries no slab). Correct them if needed: they decide the mark (L, Ch, Pt) and the drawing.`],
  [/^Voir et modifier les (\d+) éléments$/, m => `View and edit the ${m[1]} members`],
  [/^Supprimer (.+)$/, m => `Delete ${m[1]}`],
  [/^(Catégorie|Appui|Armature|Épaisseur \(cm\)|g \(kN\/m²\)|q \(kN\/m²\)|Diamètre du treillis \(mm\)|Maille \(cm\)) de (.+)$/,
    m => `${{ 'Épaisseur (cm)': 'Thickness (cm)' }[m[1]] ?? tr(m[1])} of ${m[2]}`],
  [/^tous \((\d+)\)$/, m => `all (${m[1]})`],
  [/^Vue 3D : (\d+) éléments affichés sur (\d+) niveaux$/, m => `3D view: ${m[1]} members shown on ${m[2]} levels`],
  [/^(\d+) poteaux · (\d+) poutres · (\d+) voiles · (\d+) panneaux · (\d+) niveaux(?: · (\d+) élément\(s\) incliné\(s\) non calculé\(s\), en gris)?( · hauteur d’étage non lue : 3,00 m supposés pour l’affichage)?$/,
    m => `${m[1]} columns · ${m[2]} beams · ${m[3]} walls · ${m[4]} panels · ${m[5]} levels${m[6] ? ` · ${m[6]} inclined member(s) not designed, in grey` : ''}${m[7] ? ' · storey height not read: 3.00 m assumed for the display' : ''}`],
  [/^ex\. (.+)$/, m => `e.g. ${m[1]}`],
  [/^Classeur importé : (.+)\.$/, m => `Workbook imported: ${m[1]}.`],
  [/^Import impossible : le classeur est le modèle vide : ajoutez au moins une ligne \(un élément\) sous les en-têtes des feuilles (.+), puis enregistrez et importez-le de nouveau\.$/,
    m => `Import failed: the workbook is the empty template. Add at least one row (one member) under the headers of the ${m[1]} sheets, then save and import it again.`],
  [/^Import impossible : ce classeur n'a pas le format du modèle Bénayfacile \(feuilles trouvées : (.+) ; attendues : Poteaux, Poutres, Semelles, Voiles\)\. Téléchargez le modèle Excel et recopiez-y vos éléments\.$/,
    m => `Import failed: this workbook is not in the Bénayfacile template format (sheets found: ${m[1]}; expected: Poteaux, Poutres, Semelles, Voiles). Download the Excel template and copy your members into it.`],
  [/^Import impossible : (.+)\.$/, m => `Import failed: ${m[1]}.`],
  [/^(.+), ligne (\d+) : « (.+) » n'est pas un nombre \((.+)\)\.$/, m => `${m[1]}, row ${m[2]}: “${m[3]}” is not a number (${m[4]}).`],
  [/^(.+) : colonne\(s\) obligatoire\(s\) absente\(s\) : (.+)\.$/, m => `${m[1]}: missing required column(s): ${m[2]}.`],
  [/^Projet ouvert dans Robot : (.+)\.$/, m => `Project opened in Robot: ${m[1]}.`],
  [/^Analyse lancée dans Robot \(résultats absents du fichier\)\.$/, () => 'Analysis run in Robot (results were missing from the file).'],
  [/^Ouverture impossible : (.+)\.$/, m => `Could not open: ${m[1]}.`],
  [/^Robot n'a pas pu ouvrir ce projet : (.+)\. Vérifiez que Robot Structural Analysis est installé avec sa licence sur ce poste\.$/,
    m => `Robot could not open this project: ${m[1]}. Check that Robot Structural Analysis and its licence are installed on this PC.`],
  [/^— (.+)$/, m => { const r = traduire(m[1]); return r === m[1] ? null : `— ${r}`; }],
  /* lignes de la synthèse : « 40×40 cm — Nu 472.6 kN — 6 HA12 (symétrique) » */
  [/^travées ([\d.,; ]+) m$/, m => `spans ${m[1]} m`],
  [/^(travée x|nappe sup\.) (HA.+|à revoir|—)$/, m => `${m[1] === 'travée x' ? 'x span' : 'top layer'} ${tr(m[2])}`],
  [/^(.+), (travées [\d.,; ]+ m)$/, m => `${m[1]}, ${traduire(m[2])}`],
  [/^(?=.*\d (?:cm|m)\b).+ — .+$/, m => { const r = m[0].split(' — ').map(traduire).join(' — '); return r === m[0] ? null : r; }],
  [/^(.+) : (ok|.+)$/, m => (['robot', 'engine', 'dxf', 'report'].includes(m[1]) ? `${m[1]}: ${m[2]}` : null)],
  ...PROBLEMES_EN,
];

function traduire(texte) {
  const t = String(texte).trim();
  if (!t) return texte;
  if (EN.has(t)) return texte.replace(t, EN.get(t));
  for (const [re, f] of MOTIFS) {
    const m = t.match(re);
    if (m) { const r = f(m); if (r != null) return texte.replace(t, nombresEN(r)); }
  }
  return texte;
}

/* ---- application au DOM ---- */
const ATTRS = ['title', 'aria-label', 'placeholder', 'data-feuille'];
const origTexte = new WeakMap(), dernierTexte = new WeakMap(), origAttrs = new WeakMap();
let langueCourante = 'fr';
function exclu(n) {
  const el = n.nodeType === 1 ? n : n.parentElement;
  return !el || el.closest('script, style, pre, code, [translate="no"]');
}
function traiterTexte(n) {
  if (exclu(n)) return;
  if (dernierTexte.get(n) !== n.nodeValue) origTexte.set(n, n.nodeValue);   // modifié par l'application
  const orig = origTexte.get(n);
  const v = langueCourante === 'en' ? traduire(orig) : orig;
  if (n.nodeValue !== v) n.nodeValue = v;
  dernierTexte.set(n, v);
}
function traiterElement(el) {
  if (exclu(el)) return;
  let o = origAttrs.get(el);
  if (!o) { o = {}; origAttrs.set(el, o); }
  for (const a of ATTRS) {
    if (!el.hasAttribute(a)) continue;
    const cur = el.getAttribute(a);
    if (o[a] === undefined || (cur !== o[a] && cur !== o[`${a}:en`])) o[a] = cur;
    const v = langueCourante === 'en' ? traduire(o[a]) : o[a];
    o[`${a}:en`] = v;
    if (cur !== v) el.setAttribute(a, v);
  }
}
function traduireSousArbre(racine) {
  if (racine.nodeType === 3) return traiterTexte(racine);
  if (racine.nodeType !== 1) return;
  traiterElement(racine);
  const w = document.createTreeWalker(racine, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
  while (w.nextNode()) (w.currentNode.nodeType === 3 ? traiterTexte : traiterElement)(w.currentNode);
}
const observateur = new MutationObserver((mutations) => {
  observateur.disconnect();
  for (const m of mutations) {
    if (m.type === 'characterData') traiterTexte(m.target);
    else if (m.type === 'attributes') traiterElement(m.target);
    else m.addedNodes.forEach(traduireSousArbre);
  }
  observer();
});
function observer() {
  observateur.observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTRS });
}
function definirLangue(langue) {
  langueCourante = langue === 'en' ? 'en' : 'fr';
  document.documentElement.lang = langueCourante;
  document.title = langueCourante === 'en' ? 'Bénayfacile — Structural design (BAEL / RPS)' : 'Bénayfacile — BET Structure (BAEL / RPS)';
  observateur.disconnect();
  traduireSousArbre(document.body);
  observer();
}
const LOCALE = () => (langueCourante === 'en' ? 'en-GB' : 'fr-FR');
