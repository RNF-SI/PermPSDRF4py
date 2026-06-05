#' Vérification des données brutes de chaque dispositif.
#' @description La fonction permet de sélectionner un ou plusieurs dispositifs et d'éditer un rapport de vérification des données correspondantes au format PDF.
#'
#' @author Bruciamacchie Max, Demets Valentin
#' 
#' @param repPSDRF = répertoire de travail
#' @param repData = répertoire contenant les fichiers d'inventaire
#' @param Format = format du rapport d'erreur (".docx", ".html", ".pdf")
#'
#' @importFrom rmarkdown render
#' @importFrom rmarkdown output_format
#' @importFrom rmarkdown knitr_options
#' @importFrom rmarkdown pandoc_options
#' @importFrom tools file_path_sans_ext
#' @import tcltk
#' 
#' @export

psdrf_Verif <- function(
  repPSDRF = NULL, 
  template = "psdrf_VerifDisp.Rnw"
) {
  # -- définition nulle des variables utilisées
  objects <- c(
    "IdArbres", "Dispositifs", "disp_name", "ValArbres", "Placettes", 
    "Reges", "Transect", "BMSsup30", "Reperes", "Cycles", "Tarifs"
  )
  create_null(objects)
  
  ##### 1/ Initialisation #####
  # --- choix du répertoire de travail
  setwd(repPSDRF)
  
  # -- gestion des archives
  arch1 <- "tables/psdrfDonneesBrutes.Rdata"
  arch2 <- "tables/psdrfCodes.Rdata"
  
  # -- chargement des données dans un nouvel environnement
  db = new.env() # voir TODO plus bas (charger les données ici uniquement)
  # db = global_env() # debug
  load(arch1, db)
  load(arch2, db)
  load("tables/ser.rda", db)
  load("tables/corine.rda", db)
  
  # --- choix du dispositif
  # initialisation
  check_all_msg <- 
    "Editer les rapports d'erreur pour tous les dispositifs"
  df_list <- load("tables/psdrfDonneesBrutes.Rdata")
  disp_list <- 
    choose_disp(df_list, get("Dispositifs", envir = db), check_all_msg) %>% 
    clean_names()
  
  # --- barre de progression
  disp_name <- 
    str_sub(disp_list[1], str_locate(disp_list[1], "-")[, 2] + 1, -1)
  pb_title <- "Progression"
  pb_label <- paste0(
    "Edition du/des rapport(s) d'erreur : 0% done - dispositif ", 
    disp_name, 
    " en cours."
  )
  pb <- tkProgressBar(pb_title, pb_label, 0, 100, width = 800)
  
  ##### 2/ Edition du carnet de vérification #####
  for (disp in disp_list) {
    # disp <- disp_list[1] # debug
    
    with(db, {
      # -- gestion des noms et num du dispositif
      disp_num <- as.numeric(str_sub(disp, 1, str_locate(disp, "-")[, 1] - 1)) #changement2
      disp_name <- 
        with(Dispositifs, Nom[match(disp_num, NumDisp)])

      # -- arguments relatifs au dispositifs
      last_cycle <- 
        with(Cycles, max(Cycle[NumDisp == disp_num], na.rm = T))
      ending_year <-
        with(CyclesCodes, DateFin[NumDisp == disp_num & Cycle == last_cycle])

      if (length(ending_year) > 1) {
        stop("Correction du classeur administrateur nécessaire : il y a 2 années identiques renseignées dans la feuille Cycles")
      }

      # -- création du dossier de sortie
      output_dir <- file.path("out", disp, "rapport_verif")
      dir.create(output_dir, showWarnings = F, recursive = T)

      # -- définition des arguments nécessaires au knit
      repPdf <- file.path(repPSDRF, output_dir)
      repLogos <- file.path(repPSDRF, "data/images/logos/")
      repFigures <- file.path(repPdf, "figures/")

      # -- superassignements
      # nom de la sortie en .tex
      output <<-
          paste0(repPdf, "/", disp_num, "_verif_", ending_year, ".tex")
    })
    
    # -- édition des rapports de vérification (1 template)
    print(output)
    knit2pdf(
      input = file.path("template", template), 
      output = output, 
      compiler = "pdflatex",
      quiet = TRUE,
      envir = db
    )
    clean_after_knit(output)
    
    # TODO : éviter de recharger les tables (voir filtre des tables dans le .Rnw)
    load(arch1, db)
    load(arch2, db)
    
    # -- MAJ de la barre de progression
    info <- round(match(disp, disp_list) / length(disp_list) * 100)
    pb_title <- paste0("Edition (", info, " %)")
    pb_label <- paste0(
      "Edition du/des rapport(s) d'erreur en cours : ", info, 
      "% done - dispositif ", disp_name, " \u00E9dit\u00E9."
    )
    setTkProgressBar(pb, info, pb_title, pb_label)
  } # end loop disp_list
    
    # -- close barre de progression
    close(pb)
  
  # -- message de fin
  msg <- tk_messageBox(
    type = "ok", 
    message = "Edition du/des rapport(s) d'erreur termin\u00E9e", 
    icon = "info"
  )
}