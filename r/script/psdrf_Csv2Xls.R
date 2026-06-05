##### fonction de réécriture des données au format .xslx #####
psdrf_rewrite <- function(
  tables_list = NULL, 
  sheets_list = NULL, 
  styles_list = NULL, 
  share_styles_by_col = NULL
) {
  wb <- createWorkbook()
  # noms
  disp_num <- unique(tables_list[[1]]$NumDisp)
  disp_name <- with(
    get("Dispositifs", envir = db), 
    Nom[match(disp_num, NumDisp)]) %>% 
    clean_names()
  disp <- paste0(disp_num, "-", disp_name)
  
  for (i in 1:length(tables_list)) {
    # -- données et nom de la table
    tmp <- tables_list[[i]]
    sheet <- sheets_list[i]
    print(sheet)
    
    # -- distribution des styles sur l'ensemble de la feuille à éditer
    # TODO ? : rajouter sécurité si on a une end_col > à une start_row (ex: colonne NumDisp positionnée au milieu)
    share_styles_by_sheet <- 
      get_share_styles_by_sheet(share_styles_by_col, tmp) %>% 
      mutate(sheets = sheet)
    
    # -- écriture des données dans le classeur
    addWorksheet(wb, sheet, gridLines = T)
    writeData(wb, sheet, tmp)
    
    # -- mise en forme
    layout_wb(
      wb, styles = styles_list, share_styles_by_sheet,
      style_separate_medium_row, separate_all = T
    )
    
    # -- set cell widths and cell heights
    # remove widths and heights
    removeColWidths(wb, sheet = sheet, cols = 1:dim(tmp)[2])
    removeRowHeights(wb, sheet, rows = 1)
    # new cell widths
    ## title
    setColWidths(wb, sheet = sheet, cols = 1:dim(tmp)[2], widths = "auto")
    # new cell widths
    ## title
    setRowHeights(wb, sheet, rows = 1, heights = 100)
    ## general
    setRowHeights(wb, sheet, rows = 2:dim(tmp)[2], heights = "auto")
    
    # -- commande pour figer les volets
    freezePane(wb, sheet, firstActiveRow = 2)
  } # end of loop 1:length(tables_list)
  
  # -- sauvegarde et écriture du classeur
  dir.create("out", showWarnings = F)
  
  # -- répertoire de sauvegarde
  output_dir <- 
    paste0("out/", disp, "/rewrite_xlsx")
  print(output_dir)
  dir.create(output_dir, showWarnings = F, recursive = T)
  
  # chemin du fichier de sortie
  file_path <- file.path(
    output_dir, 
    paste0(disp_num, "-", disp_name, ".xlsx")
  ) 
  saveWorkbook(wb, file_path, overwrite = TRUE)
  
  # -- message de fin
  msg <- tk_messageBox(
    type = "ok", 
    message = paste0(
      "Nouveau classeur \u00E9crit pour le dispositif ", 
      disp_num, "-", disp_name, 
      " \u00E0 l'emplacement suivant : ", 
      file.path(getwd(), output_dir)
    ), 
    icon = "info"
  )
}

##### fonction de lecture des .csv #####
read_csv <- function(rep_num = NULL) {
  # -- initialisation
  # choix du répertoire contenant les fichiers .csv
  # -- choix du répertoire de travail
  rep <- tk_choose.dir(
    caption = "Choix du r\u00E9pertoire contenant les .csv tir\u00E9s du fichier .sdf"
  )
  setwd(rep)
  
  # -- lecture des csv
  csv_list <- c(
    "AMORTAUSOLINF30.csv", "AMORTAUSOLSUP30.csv", "AMORTSURPIED.csv", "AVIVANT.csv", 
    "ESSENCE.csv", "LCODEECO.csv", "PLACETTE.csv", "REGENERATION.csv", "RESERVE.csv"
  )
  names(csv_list) <- c(
    "Transect", "BMSsup30", "BMP", "Arbres", "Essences", 
    "CodeEcolo", "Placettes", "Reges", "Dispositifs"
  )
  
  # sécurité si tous les .csv présents dans le dossier
  missing_files <- csv_list[ which(!csv_list %in% list.files(rep)) ]
  if (length(missing_files) > 1) {
    stop(
      "le fichier ", missing_files, 
      " n'est pas présent dans le dossier ", 
      basename(rep),". A compléter"
    )
  }
  
  # -- import
  for (csv in csv_list) {
    # csv <- csv_list[[1]] # debug
    # lecture
    tmp <- read.csv(
      file = csv, 
      header = T, 
      sep = ",", 
      stringsAsFactors = F, 
      encoding = "UTF-8", 
      quote = "", 
      dec = ","
    )
    
    # contrôle du nombre de colonnes
    check_dim(tmp, csv, rep)
    
    # attribution du numéro de dossier
    tmp <- tmp %>% mutate(Dossier = rep_num)
    
    # jonction avec les tables existantes
    table_name <- names(csv_list)[match(csv, csv_list)]
    
    table <- 
      if (exists(table_name, envir = -1)) {
        get(table_name) %>% 
          rbind(tmp) %>% 
          distinct()
      } else {
        tmp
      }
    
    # attribution du nom
    assign(table_name, table, envir = parent.frame())
  }
}

##### fonction de contrôle des dimensions des tables importées #####
check_dim <- function(table = NULL, file_name = NULL, rep = NULL) {
  dim_by_files <- data.frame(
    file = c(
      "AMORTAUSOLINF30.csv", "AMORTAUSOLSUP30.csv", "AMORTSURPIED.csv", "AVIVANT.csv", 
      "ESSENCE.csv", "LCODEECO.csv", "PLACETTE.csv", "REGENERATION.csv", "RESERVE.csv"
    ), 
    dim = c(12, 16, 15, 13, 6, 4, 30, 12, 5), 
    stringsAsFactors = F
  )
  
  table_name <- match( file_name, dim_by_files$file )
  file_dim <- with(dim_by_files, dim[file == file_name])
  
  if (dim(table)[2] > file_dim) {
    stop(
      "Dans le dossier ", rep, "\n le fichier ", 
      file_name, " a un nombre de colonnes trop important. A corriger"
    )
  }
}

##### fonction changement des noms #####
change_columns <- function(table) {
  # initialisation
  csv_names <- c(
    "ABROUTISSEMENT", "ANGLE", "AZIMUT", "CHABLIS", "CLASSE_0", "CLASSE_1", "CLASSE_2", "CLASSE_3", 
    "CODE", "CODE_CORINNE", "CODE_ECO", "CODE_EQUIPE", "CODE_FRT", "CODE_PLACETTE", 
    "CODE_PLACETTE_PRECEDENTE", "CODE_RESERVE", "CONTACT", "CORRECTION_AUTO_PENTE", 
    "DATE", "DECHET", "DESCRIPTION", "DIAMETRE", "DIAMETRE_1", "DIAMETRE_2", "DIAMETRE_FINAL", 
    "DIAMETRE_INITIAL", "DIAMETRE_MEDIAN", "DISTANCE_CENTRE_PL", "ECORCE", "ESSENCE", "EXPOSITION", 
    "FACTEUR_RELASCOPIQUE", "HAUTEUR", "HEURE_ARRIVEE", "HEURE_DEB_MESURE", "HEURE_DEPART", 
    "ID_AMORTAUSOLINF30", "ID_AMORTAUSOLSUP30", "ID_AMORTSURPIED", "ID_AVIVANT", "ID_ESSENCE", 
    "ID_PLACETTE", "ID_REGENERATION", "ID_RESERVE", "LATITUDE", "LONGITUDE", "LONGUEUR", "NOM", 
    "NOM_LATIN", "NOM_RESERVE", "NUMERO", "OBSERVATION", "ORNIERE", "PENTE", "POLLUTION", 
    "POURCENTAGE_CONTACT", "POURRITURE", "PRECISION", "RAYON_10M", "RAYON_20M", "SEL", 
    "SSPLACETTE", "STATUT_RESERVE", "STRATE", "STRATE_ARBORESCENTE", "STRATE_ARBUSTIVE", 
    "STRATE_HERBACEE", "STRATE_MUCINALE", "SYSTEME_GPS", "TAILLIS", "TRANSECT", "TYPE", "Dossier", "NumDisp"
  )
  
  xlsx_names <- c(
    "Abroutis", "Angle", "Azimut", "Chablis", "Recouv", "Class1", "Class2", "Class3", 
    "Essence", "CodeCorine", "CodeEcolo", "CODE_EQUIPE", "CODE_FRT", "NumPlac", 
    "CODE_PLACETTE_PRECEDENTE", "CODE_RESERVE", "Contact", "CorrectionPente", 
    "Date", "DECHET", "DESCRIPTION", "Diam", "Diam1", "Diam2", "DiamFin", 
    "DiamIni", "DiamMed", "Dist", "StadeE", "Essence", "Exposition", 
    "Coeff", "Haut", "HEURE_ARRIVEE", "HEURE_DEB_MESURE", "HEURE_DEPART", 
    "ID_AMORTAUSOLINF30", "ID_AMORTAUSOLSUP30", "ID_AMORTSURPIED", "ID_AVIVANT", "ID_ESSENCE", 
    "ID_PLACETTE", "ID_REGENERATION", "ID_RESERVE", "LATITUDE", "LONGITUDE", "Longueur", "NOM", 
    "NOM_LATIN", "NOM_RESERVE", "Id", "Observation", "ORNIERE", "Pente", "POLLUTION", 
    "Contact", "StadeD", "PrecisionGPS", "RAYON_10M", "RAYON_20M", "SEL", 
    "SsPlac", "STATUT_RESERVE", "Strate", "STRATE_ARBORESCENTE", "STRATE_ARBUSTIVE", 
    "STRATE_HERBACEE", "STRATE_MUCINALE", "SYSTEME_GPS", "Taillis", "Transect", "Type", "Dossier", "NumDisp"
  ) #"Id" à la place de Transect
  
  change_column_names <- data.frame(
    csv_names, 
    xlsx_names, 
    stringsAsFactors = F
  )
  change_binary_values <- data.frame(
    binary_values = c("O", "N", NA), 
    true = c("t", "f", NA), 
    stringsAsFactors = F
  )
  change_type_values <- data.frame(
    Init = c("A", "V", "S"), 
    Code = c(1, 2, 3), 
    stringsAsFactors = F
  )
  
  # -- changement des intitulés de colonne
  for (name in names(table)) {
    # cas où valeurs possibles = O/N -> traduire par t/f
    if (name %in% c(
      "ABROUTISSEMENT", "CHABLIS", "CONTACT", 
      "CORRECTION_AUTO_PENTE", "CONTACT", "TAILLIS"
    )) {
      table[, name] <- with(
        change_binary_values,
        true[ match(table[, name], binary_values) ]
      )
    }
    
    # cas de la colonne "Type"
    if (name == "TYPE") {
      table[, name] <- with(
        change_type_values,
        Code[match(table[, name], Init)]
      )
    }
    
    # autres cas
    names(table)[names(table) %in% name] <- change_column_names$xlsx_names[match(name, change_column_names$csv_names)]
  }
  
  # -- retour de la fonction change_columns
  return(table)
}

##### fonction de correction de valeurs en valeur nulles #####
set_null <- function(table = NULL, columns, value_to_set) {
  for (col in columns) {
    pos <- which(table[, col] == value_to_set)
    table[pos, col] <- 0
  }
  # -- retour de la fonction set_null
  return(table)
}

##### fonction de rajout d'un NumDisp (à la table Dispositifs) #####
add_NumDisp <- function (disp_table = NULL) {
  # -- chargement des données admin
  # sélection de l'archive psdrfCodes.Rdata
  arch <- tk_choose.files(caption = "S\u00E9lectionner l'archive psdrfCodes.Rdata")
  
  # chargement de l'archive arch dans un nouvel environnement
  db <<- new.env()
  load(arch, db)
  
  
  # -- rajout d'un NumDisp :
  # vérification que le nom du dispositif est bien connu
  all_disp_names <- unique(disp_table$NOM_RESERVE)
  existing_disp_names <- with(
    get("Dispositifs", envir = db),
    unique( tolower(Nom) )
  )
  
  # sélection des dispositifs à traiter
  disp_list <- tk_select.list(
    all_disp_names, 
    title = "Choix de dispositif du fichier .sdf \u00E0 \u00E9crire", 
    multiple = T
  )
  
  for (disp_name in disp_list) {
    disp_num <- 
      if (!tolower(disp_name) %in% existing_disp_names) {
        tk_select.list(
          choices = 1:1000, 
          title = "Orthographe du dispositif non reconnue.\nS\u00E9lectionnez un num\u00E9ro \u00E0 attribuer", 
          multiple = F
        )
      } else {
        with(
          get("Dispositifs", envir = db),
          NumDisp[match(tolower(disp_name), tolower(Nom))]
        )
      }
    
    # attribution du numéro de dispositif
    disp_table <- 
      disp_table %>% 
      filter(NOM_RESERVE == disp_name) %>% 
      mutate(NumDisp = disp_num)
  }
  
  # -- retour de la fonction add_NumDisp
  return(disp_table)
}

##### fonction psdrf_Csv2Xls #####
#' Ecriture du classeur d'inventaire de la base, à partir des fichiers extraits du TDS (dendro1).
#' @description Cette fonction permet d'éditer un classeur d'inventaire à partir des fichiers extraits du logiciel dendro (TDS).
#'
#' @return La fonction renvoie un classeur d'inventaire conforme à ceux de la BD
#'
#' @param separator = séparateur dans les fichiers csv
#'
#' @author Demets Valentin
#' 
#' @importFrom stringr str_sub
#' @importFrom stringr str_locate
#' @importFrom stringr str_replace_all
#' @importFrom dplyr mutate
#' @importFrom utils read.csv
#' @importFrom openxlsx createStyle
#' @importFrom openxlsx createWorkbook
#' @importFrom openxlsx modifyBaseFont
#' @importFrom openxlsx addWorksheet
#' @importFrom openxlsx writeData
#' @importFrom openxlsx addStyle
#' @importFrom openxlsx removeColWidths
#' @importFrom openxlsx removeRowHeights
#' @importFrom openxlsx setColWidths
#' @importFrom openxlsx setRowHeights
#' @importFrom openxlsx saveWorkbook
#' @import tcltk
#' 
#' @export

psdrf_Csv2Xls <- function(repPSDRF = NULL) {
  # -- définition nulle des variables utilisées
  objects <- c(
    "Transect", "BMSsup30", "BMP", "Arbres", "Essences", 
    "CodeEcolo", "Placettes", "Reges", "Dispositifs", "Cycles",
    "Observation", "NumDisp", "NumPlac", "NumArbre", "CodeCorine"
  )
  create_null(objects)
  
  ##### 1/ Initialisation #####
  # -- choix du répertoire de travail
  setwd(repPSDRF)
  
  # --initialisation de la boucle while
  rep_num = 0
  answ <- "yes"
  
  # -- lecture des dossiers contenant les .csv
  # import
  while (answ == "yes") {
    # numéro répertoire
    rep_num <- rep_num + 1
    
    # lecture
    read_csv(rep_num)
    
    # questions : autres dossiers ?
    answ <- tk_messageBox(
      type = c("yesno"), 
      message = "Y a-t-il d'autres dossiers avec des csv \u00E0 fusionner aux donn\u00E9es actuelles (plusieurs fichiers dendro) ?"
    )
  }
  
  # -- retour au répertoire de travail
  setwd(repPSDRF)
  
  ##### 2/ Traitement des données d'inventaire importées #####
  # -- Dispositifs
  Dispositifs <- 
    Dispositifs %>% 
    change_columns() %>% 
    mutate(NumDisp = NA) %>% 
    add_NumDisp()
  
  # -- Placettes
  Placettes <- 
    Placettes %>% 
    left_join(
      Dispositifs,
      by = c("ID_RESERVE", "Dossier")
    ) %>% 
    change_columns() %>% 
    mutate(Cycle = 1) %>% 
    set_null("Pente", -1) %>% 
    filter(!is.na(NumDisp))
  
  # -- Cycles
  Cycles_columns <- c(
    "NumDisp", "NumPlac", "Cycle", "Coeff", 
    "Date", "DiamLim", "Ann\u00E9e"
  )
  Cycles <- 
    Placettes %>% 
    mutate(
      DiamLim = NA,
      Annee = str_sub(Date, 1, str_locate(Date, "-")[1] - 1),
      Annee = as.numeric(Annee)
    ) %>% 
    rename("Ann\u00E9e" = "Annee") %>% 
    select(Cycles_columns)
  
  # -- Transect
  Transect_columns <- c(
    "NumDisp", "NumPlac", "Id", "Cycle", "Essence", 
    "Transect", "Dist", "Diam", "Contact", "Angle", 
    "Chablis", "StadeD", "StadeE", "Observation"
  )
  Transect <- 
    Transect %>% 
    change_columns() %>% 
    left_join(
      Placettes, 
      by = c("ID_PLACETTE", "Dossier")
    ) %>% 
    left_join(
      Essences, 
      by = c("Essence" = "NOM", "Dossier")
    ) %>% 
    mutate(
      Id = NA,
      Essence = CODE,
      Dist = NA
    ) %>% 
    group_by(NumDisp, NumPlac) %>% 
    mutate(Id = 1:length(NumPlac)) %>% 
    ungroup() %>% 
    filter(!is.na(NumDisp)) %>% 
    select(Transect_columns)
  
  # -- BMSsup30
  BMSsup30_columns <- c(
    "NumDisp", "NumPlac", "Id", "NumArbre", "Cycle", 
    "Essence", "Azimut", "Dist", "DiamIni", "DiamMed", "DiamFin", 
    "Longueur", "Contact", "Chablis", "StadeD", "StadeE", "Observation"
  )
  BMSsup30 <- 
    BMSsup30 %>% 
    change_columns() %>% 
    left_join(
      Placettes, 
      by = c("ID_PLACETTE", "Dossier")
    ) %>% 
    left_join(
      Essences, 
      by = c("Essence" = "NOM", "Dossier")
    ) %>% 
    mutate(
      NumArbre = NA,
      Essence = CODE
    ) %>% 
    set_null(c("DiamIni", "DiamMed", "DiamFin", "Contact"), -1) %>% 
    filter(!is.na(NumDisp)) %>% 
    select(BMSsup30_columns)
  
  # -- Arbres
  Arbres_columns <- c(
    "NumDisp", "NumPlac", "NumArbre", "Cycle", 
    "Essence", "Azimut", "Dist", "Diam1", "Diam2", 
    "Type", "Haut", "StadeD", "StadeE", "Taillis", 
    "Coupe", "Limite", "CodeEcolo", "Ref_CodeEcolo", 
    "Observation"
  )
  Arbres <- 
    Arbres %>% 
    select(-PENTE) %>% # N.B : PENTE à récupérer dans Placettes
    full_join(
      BMP, 
      by = c(
        "ID_PLACETTE", "NUMERO", "AZIMUT", "DISTANCE_CENTRE_PL", 
        "ESSENCE", "DIAMETRE_1", "CODE_ECO", "OBSERVATION", "Dossier"
      )
    ) %>% 
    select(-PENTE) %>% 
    change_columns() %>% 
    left_join(
      Placettes, 
      by = c("ID_PLACETTE", "Dossier")
    ) %>% 
    left_join(
      Essences, 
      by = c("Essence" = "NOM", "Dossier")
    ) %>% 
    mutate(
      Essence = CODE,
      Dist = as.numeric(Dist),
      Coupe = NA,
      Limite = NA,
      Ref_CodeEcolo = NA
    ) %>% 
    set_null("Haut", -1) %>% 
    # création des NumArbre
    arrange(NumDisp, NumPlac, Azimut, Dist) %>% 
    group_by(NumDisp, NumPlac) %>%
    mutate(NumArbre = 1:length(NumPlac)) %>%
    ungroup() %>% 
    filter(!is.na(NumDisp)) %>% 
    select(Arbres_columns)
  
  # -- Rege
  Reges_columns <- c(
    "NumDisp", "NumPlac", "SsPlac", "Cycle", "Essence", 
    "Recouv", "Class1", "Class2", 
    "Class3", "Taillis", "Abroutis", "Observation"
  )
  Reges <- 
    Reges %>% 
    change_columns() %>% 
    left_join(
      Placettes, 
      by = c("ID_PLACETTE", "Dossier")
    ) %>% 
    left_join(
      Essences, 
      by = c("Essence" = "NOM", "Dossier")
    ) %>% 
    mutate(
      Essence = CODE,
      Recouv = as.numeric(Recouv),
      Class1 = as.numeric(Class1),
      Class2 = as.numeric(Class2),
      Class3 = as.numeric(Class3)
    ) %>% 
    filter(!is.na(NumDisp)) %>% 
    select(Reges_columns)
  
  # -- Essences
  Essences <- change_columns(Essences)
  
  # -- CodeEcolo
  CodeEcolo <- change_columns(CodeEcolo)
  
  # -- Placettes - fin
  Placettes_columns <- c(
    "NumDisp", "NumPlac", "Cycle", "Strate", "PoidsPlacette", "Pente", 
    "CorrectionPente", "Exposition", "Habitat", "Station", 
    "Typologie", "Groupe", "Groupe1", "Groupe2", "Ref_Habitat", "Precision_Habitat", 
    "Ref_Station", "Ref_Typologie", "Descriptif_Groupe", "Descriptif_Groupe1", 
    "Descriptif_Groupe2", "Date_Intervention", "Nature_Intervention", "Gestion", "PrecisionGPS", "Cheminement"
  )
  Placettes <- 
    Placettes %>% 
    mutate(
      CodeCorine = ifelse(CodeCorine %in% c("", NA), NA, CodeCorine),
      Ref_Habitat = ifelse(!is.na(CodeCorine), "Corine", NA),
      Precision_Habitat = NA, 
      Date_Intervention = NA, 
      Nature_Intervention = NA, 
      Cheminement = NA, 
      Gestion = NA, 
      PoidsPlacette = NA, 
      Station = NA, 
      Ref_Station = NA, 
      Ref_Typologie = NA, 
      Descriptif_Groupe = NA, 
      Descriptif_Groupe1 = NA, 
      Descriptif_Groupe2 = NA, 
      Typologie = NA, 
      Groupe = NA, 
      Groupe1 = NA, 
      Groupe2 = NA, 
      Habitat = ifelse(!is.na(CodeCorine), CodeCorine, NA)
    ) %>% 
    filter(!is.na(NumDisp)) %>% 
    select(Placettes_columns)
  
  
  ##### 3/ Réécriture du classeur d'inventaire #####
  # -- définition des niveaux de style
  # niveau 1
  style_level_1 <- c("NumDisp", "Cycle", "NumPlac", "NumArbre", "Id")
  
  # niveau 2
  style_level_2 <- c(
    "Transect", "Essence", "Azimut", "Distance", "Orientation", 
    "Diam", "Diam1", "Diam2", "DiamIni", "DiamMed", "DiamFin", 
    "Haut",  
    "Longueur", "Angle", "Contact", "Chablis", 
    "Recouv", "Class1", "Class2", "Class3", #"Total", 
    "Taillis", "Limite", "CodeEcolo", 
    "Type", "StadeE","StadeD", "Coupe", 
    "Abroutis", "Repere",  
    "Coeff", "DiamLim", "Date",
    "Ref_CodeEcolo", "Ann\u00E9e", 
    "Strate", "PoidsPlacette", "Pente", 
    "CorrectionPente", "Exposition", "Habitat", "Station", 
    "Typologie", "Groupe", "Groupe1", "Groupe2", "Ref_Habitat", "Precision_Habitat", 
    "Ref_Station", "Ref_Typologie", "Descriptif_Groupe", "Descriptif_Groupe1", 
    "Descriptif_Groupe2", "Date_Intervention", "Nature_Intervention", "Gestion", "PrecisionGPS", "Cheminement"
  )
  
  # niveau 3
  style_level_3 <- c("Observation", "Observations", "Cheminement")
  # niveau 4
  style_level_4 <- c("HautV")
  
  style_levels <- list(
    style_level_1,
    style_level_2,
    style_level_3,
    style_level_4
  )
  names(style_levels) <- c(
    "style_level_1",
    "style_level_2",
    "style_level_3",
    "style_level_4"
  )
  
  # -- distribution des styles entre les intitulés de colonne
  share_styles_by_col <- 
    get_share_styles_by_col(style_levels)
  
  # -- liste des tables à éditer
  tables_list <- list( # TODO : nécessaire de garder arbres ? ou ne garder que Arbres ?
    Placettes,
    Cycles,
    Arbres,
    Reges, 
    Transect,
    BMSsup30
  )
  sheets_list <- c(
    "Placettes",
    "Cycles",
    "Arbres",
    "Rege",  
    "Transect",
    "BMSsup30"
  )
  # -- appel de la fonction psdrf_rewrite
  psdrf_rewrite(
    tables_list, sheets_list, 
    styles_levels, share_styles_by_col
  )
}
