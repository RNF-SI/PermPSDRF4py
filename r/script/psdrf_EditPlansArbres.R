#' Edition des fichiers plans d'arbres relevés sur la placette.
#' @description La fonction édite les plans d'arbres par placettes (PDF) pour chaque dispositif retenu.
#'
#' @param repPSDRF = répertoire de travail
#'
#' @author Bruciamacchie Max, Demets Valentin
#' 
#' @importFrom stringr str_sub
#' @importFrom stringr str_locate
#' @importFrom stringr str_replace_all
#' @importFrom knitr knit2pdf
#' @import tcltk
#' 
#' @export

psdrf_EditPlansArbres <- function(
  repPSDRF = NULL, 
  template = "psdrf_PlanArbres.Rnw"
  ) {
  # -- définition nulle des variables utilisées
  objects <- 
    c("Dispositifs", "IdArbres", "nom1", "Nom1", "ValArbres")
  create_null(objects)
  
  ##### 1/ Initialisation #####
  # -- choix du répertoire de travail
  setwd(repPSDRF)
  
  # -- gestion des archives
  arch1 <- "tables/psdrfDonneesBrutes.Rdata"
  arch2 <- "tables/psdrfCodes.Rdata"
  
  # -- chargement des données dans un nouvel environnement
  db = new.env() # voir TODO plus bas (charger les données ici uniquement)
  # db = global_env() # debug
  load(arch1, db)
  load(arch2, db)
  
  # -- disp_num du dispositif
  # initialisation
  check_all_msg <- "S\u00E9lectionner tous les dispositifs"
  df_list <- load("tables/psdrfDonneesBrutes.Rdata")
  disp_list <- 
    choose_disp(df_list, get("Dispositifs", envir = db), check_all_msg) %>% 
    clean_names()
  
  # --  création de la barre de progression
  disp_name <- 
    str_sub(disp_list[1], str_locate(disp_list[1], "-")[, 2] + 1, -1)
  pb_title <- "Progression"
  pb_label <- paste0(
    "Edition des plans d'arbres par placettes : 0% done - dispositif ", 
    disp_name, 
    " en cours."
  )
  pb <- tkProgressBar(pb_title, pb_label, 0, 100, width = 800)
  
  
  ##### 2/ Edition des plans d'arbres #####
  for (disp in disp_list) {
    
    with(db, {
      # -- gestion des noms et num du dispositif
      disp_num <- as.numeric(str_sub(disp, 1, str_locate(disp, "-")[, 1] - 1)) #changement2
      disp_disp_name <- 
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
      output_dir <- file.path("out", disp, "remesures/plans_arbres/")
      dir.create(output_dir, showWarnings = F, recursive = T)
      
      # -- définition des arguments nécessaires au knit
      repPdf <- file.path(repPSDRF, output_dir)
      repFigures <- file.path(repPdf, "figures/")
      
      
      # -- superassignements
      # nom de la sortie en .tex
      output <<-
        paste0(repPdf, "/", disp_num, "_plans_arbres_",  ending_year, ".tex")
    })
    
    # -- édition des plans arbres
    knit2pdf(
      input = paste0("template/", template),
      output = output,
      compiler = "pdflatex", 
      quiet = TRUE,
      envir = db
    )
    clean_after_knit(output)
    
    # -- MAJ de la barre de progression
    info <- round(match(disp, disp_list) / length(disp_list) * 100)
    pb_title <- paste0("Edition (", info, " %)")
    pb_label <- paste0(
      "Edition des plans d'arbres par placettes : ", info, 
      "% done - dispositif ", disp_name, " \u00E9dit\u00E9."
    )
    setTkProgressBar(pb, info, pb_title, pb_label)
  } # end of loop disp_list
  
  # -- close barre de progression
  close(pb)
  ##### / \ #####
  
  # -- message fin
  msg <- tk_messageBox(
    type = "ok",
    message = "Edition(s) des plans d'arbres par placettes termin\u00E9e(s)",
    icon = "info"
  )
}