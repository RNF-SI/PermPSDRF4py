#' Importation des données d'inventaire dans une archive RData
#' @description Import des classeurs Excel de chaque réserve et sauvegarde dans l'archive
#' psdrfDonneesBrutes.RData.
#' TODO : détailler le détail de la fonction
#'
#' @return La fonction exporte dans le dossier Tables l'archive suivante :
#' psdrfDonneesBrutes.RData
#'
#' @author Bruciamacchie Max, Demets Valentin
#' 
#' @param repPSDRF = répertoire de travail
#' @param files = liste des classeurs d'inventaire 
#' 
#' @importFrom dplyr %>%
#' @importFrom dplyr distinct
#' @importFrom dplyr left_join
#' @importFrom gWidgets2 gmessage
#' @importFrom openxlsx convertToDate
#' @importFrom openxlsx read.xlsx
#' @importFrom stringr str_sub
#' @importFrom stringr str_locate
#' @import tcltk
#' 
#' @export

psdrf_Xls2Rdata <- function(repPSDRF, files) {
  print(files)
  # -- définition nulle des variables utilisées (cf règles de mise en forme des packages R)
  objects <- c(
    "Abroutis", "Angle", "Azimut", "Chablis", "Cheminement", "Class1", 
    "Class2", "Class3", "CodeEcolo", "Contact", "CorrectionPente", "Coupe", 
    "Cycle", "Date_Intervention", "Descriptif_Groupe", "Descriptif_Groupe1", 
    "Descriptif_Groupe2", "Diam", "Diam1", "Diam2", "DiamFin", "DiamIni", "DiamMed", 
    "Dist", "Essence", "Exposition", "Gestion", "Groupe", "Groupe1", 
    "Groupe2", "Habitat", "Haut", "Id", "Limite", "Longueur", "Nature_Intervention", 
    "NumArbre", "NumDisp", "NumPlac", "Observation", 
    "Pente", "PoidsPlacette", "Precision_Habitat", "PrecisionGPS", "Recouv", 
    "Ref_CodeEcolo", "Ref_Habitat", "Ref_Station", "Ref_Typologie", "Repere", 
    "SsPlac", "StadeD", "StadeE", "Station", "Strate", "Taillis", "Type", "Typologie"
  )
    create_null(objects)
    
  ##### 1/ Initialisation #####
  # -- choix du répertoire de travail
  setwd(repPSDRF)
  
  # -- barre de progression
  pb <- tkProgressBar( # barre de progression
    "Progression", "Importation des classeurs d'inventaire (%)", 
    0, 100, width = 500
  )
  
  # -- initialisation des tables d'import
  Placettes <- data.frame()
  Arbres    <- data.frame()
  PCQM      <- data.frame()
  Reges     <- data.frame()
  Transect  <- data.frame()
  BMSsup30  <- data.frame()
  Reperes   <- data_frame(
    NumDisp = numeric(), 
    NumPlac = character(), 
    Azimut = numeric(), 
    Dist = numeric(), 
    Diam = numeric(), 
    Repere = character(), 
    Observation = character()
  )
  Cycles    <- data.frame()
  
  # -- création des vecteurs d'erreur
  ErrPlacettes <- c()
  ErrArbres <- c()
  ErrPCQM <- c()
  ErrRege <- c()
  ErrTransect <- c()
  ErrBMSsup30 <- c()
  ErrReperes <- c()
  ErrCycles <- c()
  
  # EC : je n'ai pas mis la partie "Tests si archives déjà en mémoire" de l'AFI. Est ce utile?
  ##### / \ #####
  
  ##### 2/ Import des classeurs d'inventaire #####
  # -- liste des fichiers
  temp <- which(str_detect(files, fixed("~$")))
  if (length(temp) > 0) files <- files[-temp]
  
  # --  boucle d'import
  for (i in 1:length(files)) {
    file <- files[[i]]
    print(file)

    # détection du protocole :
    ListSheetNames <- getSheetNames(file)
    # TODO : faire une fonction pour lire les différentes tables ?
    if (!is.element("BMSsup20", ListSheetNames)) {
      # -- hors module méditerrannée
      # arbres
      PCQM_tmp <- data.frame(
        NumDisp = numeric(), 
        NumPlac = character(), 
        Cycle = numeric(), 
        Quart = character()
      )
      Arbres_tmp <- read.xlsx(file, sheet = "Arbres")
      if (!"CodeSanit" %in% names(Arbres_tmp)) {
        Arbres_tmp <- 
          Arbres_tmp %>% mutate(HautV = NA, CodeSanit = NA)
      }
      Arbres_tmp <- 
        Arbres_tmp %>% 
        select(one_of(
          "NumDisp", "NumPlac", "NumArbre", "Cycle", # Quart, Population
          "Essence", "Azimut", "Dist", 
          "Diam1", "Diam2", "Type", "Haut", #Diam
          
          "HautV", 
          
          "StadeD", "StadeE", "Taillis", 
          "Coupe", "Limite", "CodeEcolo", 
          "Ref_CodeEcolo", 
          
          "CodeSanit", 
          
          "Observation"
        ))
      if (
        is.element(TRUE, is.na(Arbres_tmp$NumDisp)) & 
        dim(Arbres_tmp)[1] > 0
      ) {
        ErrArbres <- c(
          ErrArbres, 
          str_sub(file, 1, str_locate(file, " ")-1)[1]
        )
      }
      
      # bois mort au sol par surface fixe
      BMSsup30_tmp <- read.xlsx(file, sheet = "BMSsup30")
      if (!"Orientation" %in% names(BMSsup30_tmp)) {
        BMSsup30_tmp <- 
          BMSsup30_tmp %>% 
          mutate(
            Orientation = NA, 
            AzimutS = NA, 
            DistS = NA, 
            Diam130 = NA, 
            RatioHaut = NA
          )
      }
      BMSsup30_tmp <- 
        BMSsup30_tmp %>% 
        select(one_of(
          "NumDisp", "NumPlac", "Id", "NumArbre", "Cycle", 
          "Essence", "Azimut", "Dist", 
          
          "Orientation", "AzimutS", "DistS", 
          
          "DiamIni", "DiamMed", "DiamFin", 
          
          "Diam130", 
          
          "Longueur", "Contact", "Chablis", 
          "StadeD", "StadeE", "Observation"
        ))
      if (length(BMSsup30_tmp$NumDisp) > 0) {
        if (
          is.element(TRUE, is.na(BMSsup30_tmp$NumDisp)) & 
          dim(BMSsup30_tmp)[1] > 0
        ) {
          ErrBMSsup30 <- c(
            ErrBMSsup30, 
            str_sub(file, 1, str_locate(file, " ") - 1)[1]
          )
        }
      } else {
        BMSsup30_tmp <- data_frame(
          NumDisp = numeric(), 
          NumPlac = character(), 
          Id = logical(), 
          NumArbre = logical(), 
          Cycle = numeric(), 
          Essence = character(), 
          Azimut = logical(), 
          Dist = numeric(), 
          Orientation = logical(), 
          AzimutS = logical(), 
          DistS = logical(), 
          DiamIni = numeric(), 
          DiamMed = numeric(), 
          DiamFin = numeric(), 
          Diam130 = logical(), 
          Longueur = numeric(), 
          Contact = logical(), 
          Chablis = logical(), 
          StadeD = logical(), 
          StadeE = logical(), 
          Observation = logical()
        )
        print(paste0("Attention colonne NumDisp vide dans la feuille BMSsup30 pour le dispositif ", file))
      }
    } else {
      # -- module méditerrannée
      # arbres
      Arbres_tmp <- data.frame(
        NumDisp = numeric(), 
        NumPlac = character(), 
        Cycle = numeric(), 
        Azimut = numeric(),
        Dist = numeric(),
        Diam1 = numeric(), 
        Diam2 = numeric()
      )
      PCQM_tmp <- read.xlsx(file, sheet = "Arbres")
      if (
        is.element(TRUE, is.na(PCQM_tmp$NumDisp)) & 
        dim(PCQM_tmp )[1] > 0
      ) {
        ErrArbres <- c(
          ErrArbres, 
          str_sub(file, 1, str_locate(file, " ")-1)[1]
        )
      }
      
      # bois mort au sol par surface fixe
      BMSsup30_tmp <- read.xlsx(file, sheet = "BMSsup20")
      if (!"Orientation" %in% names(BMSsup30_tmp)) {
        BMSsup30_tmp <- 
          BMSsup30_tmp %>% 
          mutate(
            Orientation = NA, 
            AzimutS = NA, 
            DistS = NA, 
            Diam130 = NA, 
            RatioHaut = NA
          )
      }
      BMSsup30_tmp <- 
        BMSsup30_tmp %>% 
        select(one_of(
          "NumDisp", "NumPlac", "Id", "NumArbre", "Cycle", 
          "Essence", "Azimut", "Dist", 
          
          "Orientation", "AzimutS", "DistS", 
          
          "DiamIni", "DiamMed", "DiamFin", 
          
          "Diam130", 
          
          "Longueur", "Contact", "Chablis", 
          "StadeD", "StadeE", "Observation"
        ))
      if (length(BMSsup30_tmp$NumDisp) > 0) {
        if (
          is.element(TRUE, is.na(BMSsup30_tmp$NumDisp)) & 
          dim(BMSsup30_tmp)[1] > 0
        ) {
          ErrBMSsup30 <- c(
            ErrBMSsup30, 
            str_sub(file, 1, str_locate(file, " ")-1)[1]
          )
        }
      } else {
        print(paste0("Attention colonne NumDisp vide dans la feuille BMSsup30 pour le dispositif ", file))
      }
    }
    
    # placettes
    Placettes_tmp <- 
      read.xlsx(file, sheet = "Placettes") %>%
      select(
        NumDisp, NumPlac, Cycle, Strate, PoidsPlacette, 
        Pente, CorrectionPente, Exposition, PrecisionGPS, 
        Habitat, Station, Typologie, Groupe, Groupe1, Groupe2, 
        Ref_Habitat, Precision_Habitat, Ref_Station, Ref_Typologie, 
        Descriptif_Groupe, Descriptif_Groupe1, Descriptif_Groupe2, 
        Date_Intervention, Nature_Intervention, Gestion, Cheminement
      )
    if (
      is.element(TRUE, is.na(Placettes_tmp$NumDisp)) & 
      dim(Placettes_tmp)[1] > 0
    ) {
      ErrPlacettes <- c(ErrPlacettes, file)
    }
    
    # régénération
    Rege_tmp <- 
      read.xlsx(file, sheet = "Rege") %>%
      select(
        NumDisp, NumPlac, Cycle, SsPlac, Essence, 
        Recouv, Class1, Class2, Class3,
        Taillis, Abroutis, Observation
      )
    if (length(Rege_tmp$NumDisp) > 0) {
      if (
        is.element(TRUE, is.na(Rege_tmp$NumDisp)) & 
        dim(Rege_tmp)[1] > 0
      ) {
        ErrRege <- c(
          ErrRege, 
          str_sub(file, 1, str_locate(file, " ")-1)[1]
        )
      }
    } else {
      print(paste0("Attention colonne NumDisp vide dans la feuille Rege pour le dispositif ", file))
    }
    
    # transects de bois mort
    Transect_tmp <- 
      read.xlsx(file, sheet = "Transect") %>%
      select(
        NumDisp, NumPlac, Id, Cycle, 
        Essence, Transect, Dist, 
        Diam, Contact, Angle, Chablis, 
        StadeD, StadeE, Observation
      )
    if (
      is.element(TRUE, is.na(Transect_tmp$NumDisp)) & 
      dim(Transect_tmp)[1] > 0
    ) {
      ErrTransect <- c(
        ErrTransect, 
        str_sub(file, 1, str_locate(file, " ")-1)[1]
      )
    }
    
    # repères
    Reperes_tmp <- 
      read.xlsx(file, sheet = "Reperes") %>%
      select(
        NumDisp, NumPlac, Azimut, Dist, 
        Diam, Repere, Observation
      )
    if (suppressWarnings(
      is.element(TRUE, is.na(Reperes_tmp$NumDisp)) & 
      dim(Reperes_tmp)[1] > 0
    )) {
      ErrReperes <- c(
        ErrReperes, 
        str_sub(file, 1, str_locate(file, " ")-1)[1]
      )
    }
    
    # cycles
    Cycles_tmp <- read.xlsx(file, sheet = "Cycles")
    if (
      is.element(TRUE, is.na(Cycles_tmp$NumDisp)) & 
      dim(Cycles_tmp)[1] > 0
    ) {
      ErrCycles <- c(
        ErrCycles, 
        str_sub(file, 1, str_locate(file, " ")-1)[1]
      )
    }
    Cycles_tmp$Annee <- as.numeric(as.character(Cycles_tmp[, "Ann\u00E9e"]))
    Cycles_tmp[, "Ann\u00E9e"] <- NULL
    pos1 <- which(Cycles_tmp$Annee > 3000)
    if (length(pos1) > 0) {
      Cycles_tmp$Annee <- convertToDate(Cycles_tmp$Annee)
      Cycles_tmp$Annee <- format(Cycles_tmp$Annee, "%Y")
      pos <- which(Cycles_tmp$Annee < 2000)
      if (length(pos) > 0) {
        print(paste0("Attention valeurs d'ann\u00E9e fausses dans la feuille Cycles pour le dispositif ", 
                     file, 
                     ". Correction auto :Ann\u00E9e r\u00E9cup\u00E9r\u00E9e depuis date"))
        Cycles_tmp$Annee <- format(Cycles_tmp$Date, "%Y")
        Cycles_tmp$Annee <- as.numeric(Cycles_tmp$Annee)
      }
    }
    
    # -- stacking df
    Placettes <- 
      Placettes %>% 
      rbind(Placettes_tmp) %>%
      mutate(NumPlac = as.character(NumPlac),
             PoidsPlacette = as.numeric(PoidsPlacette)) #test
    
    Arbres <- 
      Arbres %>% 
      rbind(Arbres_tmp) %>%
      mutate(
        NumDisp = as.numeric(NumDisp), 
        NumPlac = as.character(NumPlac), 
        Cycle = as.numeric(Cycle), 
        Azimut = as.numeric(Azimut),
        Dist = as.numeric(Dist),
        Diam1 = as.numeric(Diam1), 
        Diam2 = as.numeric(Diam2)
      )
    
    PCQM <- 
      PCQM %>% 
      rbind(PCQM_tmp ) %>%
      mutate(
        NumDisp = as.numeric(NumDisp), 
        NumPlac = as.character(NumPlac), 
        Cycle = as.numeric(Cycle)
      )
    
    Reges <- 
      Reges %>% 
      rbind(Rege_tmp) %>%
      mutate(
        NumDisp = as.numeric(NumDisp), 
        NumPlac = as.character(NumPlac), 
        Cycle = as.numeric(Cycle)
      )
    
    Transect <- 
      Transect %>% 
      rbind(Transect_tmp) %>%
      mutate(
        NumDisp = as.numeric(NumDisp), 
        NumPlac = as.character(NumPlac), 
        Cycle = as.numeric(Cycle), 
        Diam = as.numeric(Diam), 
        Angle = as.numeric(Angle)
      )
    
    BMSsup30 <- 
      BMSsup30 %>% 
      rbind(BMSsup30_tmp) %>%
      mutate(
        NumDisp = as.numeric(NumDisp), 
        NumPlac = as.character(NumPlac), 
        Cycle = as.numeric(Cycle), 
        Essence = as.character(Essence), 
        DiamIni = as.numeric(DiamIni), 
        DiamMed = as.numeric(DiamMed), 
        DiamFin = as.numeric(DiamFin), 
        Longueur = as.numeric(Longueur), 
        Dist = as.numeric(Dist)
      )
    
    if (dim(Reperes_tmp)[1] > 0) {
      Reperes   <- 
        Reperes %>% 
        rbind(Reperes_tmp) %>%
        mutate(NumPlac = as.character(NumPlac))
    }
    
    Cycles <- 
      Cycles %>% 
      rbind(Cycles_tmp) %>%
      mutate(
        NumDisp = as.numeric(NumDisp), 
        NumPlac = as.character(NumPlac),
        Coeff = as.numeric (Coeff)
      )
    
    # -- MAJ de la barre de progression
    info <- round(i / length(files) * 100)
    setTkProgressBar(
      pb, info, 
      paste0("Importation des classeurs d'inventaire en cours : (", info, " %)"), 
      paste0(info, "% done")
    )
  }
  
  # -- bilan des erreurs
  Err <- c() # attention : il est important qu'aucun vide dans les NumDisp ne passe car
  # les Verif se font par rapport à NumDisp. Impossible de localiser le vide (quel
  # dispositif ?) ailleurs qu'à cette étape
  for (var in c(
    "ErrPlacettes", "ErrArbres", "ErrRege", "ErrTransect", 
    "ErrBMSsup30", "ErrReperes", "ErrCycles"
  )) {
    if (length(get(var)) > 0) {
      assign(var, paste0("Num\u00E9ro de dispositif vide d\u00E9tect\u00E9 dans la feuille ", str_sub(var, 4, -1), " du dispositif ", paste0(get(var), collapse = ", "), ". A compl\u00E9ter"))
      
      Err <- ifelse(
        length(Err) > 0, 
        paste(Err, get(var), sep = "\n"), 
        get(var)
      )
    }
  }
  if (length(Err) > 0) {
    warning(Err)
  }
  
  # -- réorganisation des tables
  if (dim(Arbres)[1] > 0) {
    Arbres <- 
      Arbres %>% 
      mutate(Taillis = ifelse(is.na(Taillis), "f", Taillis))
    IdArbres <- 
      Arbres %>% 
      select(NumDisp, NumPlac, NumArbre, Essence, Azimut, Dist) %>%
      distinct()
    IdArbres$IdArbre <- 1:dim(IdArbres)[1]
    
    Arbres <- Arbres %>% left_join(IdArbres)
    ValArbres <- 
      Arbres %>% 
      select("IdArbre", names(Arbres)[!names(Arbres) %in% names(IdArbres)])
  }
  if (dim(PCQM)[1] > 0) {
    PCQM <- PCQM %>% mutate(Haut = as.numeric(Haut))
  }
  
  # -- corrections
  if (dim(Transect)[1] > 0) Transect$Angle[which(is.na(Transect$Angle))] <- 0
  
  Placettes$Pente[which(is.na(Placettes$Pente))] <- 0
  
  if (dim(Reges)[1] > 0) {
    Reges <- 
      Reges %>% 
      mutate(
        Recouv = ifelse(is.na(Recouv), 0, Recouv),
        Class1 = ifelse(is.na(Class1), 0, Class1),
        Class2 = ifelse(is.na(Class2), 0, Class2),
        Class3 = ifelse(is.na(Class3), 0, Class3),
        Taillis = ifelse(is.na(Taillis), 0, Taillis),
        Abroutis = ifelse(is.na(Abroutis), 0, Abroutis)
      )
  }
  close(pb)
  ##### / \ #####
  
  ##### 3/ Sauvegarde #####
  setwd(repPSDRF)
  dir.create("tables", showWarnings = F)
  save(
    Placettes, IdArbres, ValArbres, PCQM, Reges, 
    Transect, BMSsup30, Reperes, Cycles, 
    file = "tables/psdrfDonneesBrutes.Rdata"
  )
  msg <- tk_messageBox(
    type = "ok", 
    message = "Importation des classeurs d'inventaire termin\u00E9e", icon = "info"
  )
}

