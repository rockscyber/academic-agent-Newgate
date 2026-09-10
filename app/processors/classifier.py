def classify_email(email):
    subject = email["subject"].lower()
    body = email["body"].lower()

    text = subject + " " + body

    if any(word in text for word in [
        "examen",
        "rattrapage",
        "contrôle",
        "controle"
    ]):
        return "EXAMEN"

    if any(word in text for word in [
        "td",
        "travaux dirigés",
        "travaux diriges"
    ]):
        return "TD"

    if any(word in text for word in [
        "tp",
        "travaux pratiques"
    ]):
        return "TP"

    if any(word in text for word in [
        "support de cours",
        "cours",
        "chapitre",
        "polycopié",
        "polycopie"
    ]):
        return "SUPPORT_COURS"

    if any(word in text for word in [
        "attestation",
        "document administratif",
        "documents administratifs"
    ]):
        return "ATTESTATION"

    if any(word in text for word in [
        "emploi du temps",
        "planning",
        "horaire",
        "séance",
        "seance"
    ]):
        return "EMPLOI_DU_TEMPS"

    if any(word in text for word in [
        "scolarité",
        "scolarite",
        "bulletin",
        "réclamation",
        "reclamation",
        "information"
    ]):
        return "INFORMATION_SCOLAIRE"

    if any(word in text for word in [
        "administration",
        "administratif"
    ]):
        return "ADMINISTRATION"

    return "OTHER"
