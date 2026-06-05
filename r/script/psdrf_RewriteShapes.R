#' Fusion des fichiers de localisation des placettes PSDRF
#' @description Fonction permettant de fusionner les différents fichiers SIG contenant les localisations des placettes PSDRF.

#'
#' @return La fonction renvoie un fichier SIG unique dans lequel figurent les informations des couches fusionnées (champs NumDisp, NumPlac)
#'
#' @param repPSDRF = répertoire de travail
#' @param Renumeroter = renuméroter les dispositifs à partir de la table Num (logical)
#' @param Num = data frame contenant la nouvelle numérotation des dispositifs. Contient les colonnes de la table Cycles du classeur psdrfListes + une colonne 'NumDisp_New' contenant la nouvelle numérotation.
#'
#' @author Demets Valentin
#' @importFrom dplyr arrange
#' @importFrom dplyr group_by
#' @importFrom dplyr mutate
#' @importFrom dplyr summarise
#' @importFrom dplyr ungroup
#' @importFrom rgdal readOGR
#' @importFrom tcltk tkProgressBar
#' @importFrom tcltk setTkProgressBar
#' @importFrom tcltk tk_select.list
#' @importFrom sp proj4string
#' @importFrom tcltk tk_messageBox
#' @importFrom sp spTransform
#' @importFrom sp CRS
#' @importFrom rgdal writeOGR
#' @importFrom sp coordinates
#' @importFrom stringr str_replace_all
#' @export


psdrf_rewrite_shapes <- function(repPSDRF) {
  # -- définition nulle des variables utilisées
  objects <- c(
    "coords.x1", "coords.x2", "Dispositifs", "gUnion", "NumDisp", 
    "NumPlac", "SpatialPolygonsDataFrame"
  )
  create_null(objects)
  
  ##### 1/ Initialisation #####
  # -- choix du répertoire de travail
  setwd(repPSDRF)
  
  # --- chargement des données --- ####
  load("tables/psdrfDonneesBrutes.RData")
  load("tables/psdrfCodes.RData")
  
  # -- gestion des sorties
  # répertoire
  output_dir <- file.path(repPSDRF,"out/SIG/rewrite/placettes")
  dir.create(output_dir, showWarnings = F, recursive = T)
  
  # fichier
  layer_name <- "Plac_PSDRF_L93"
  ##### /\ #####
  
  ##### 2/ Lecture du/des shape(s) #####
  # -- lecture du/des shape(s) des placettes
  sf <- read_shp()
  
  # -- détection des géométries != de points
  geometry_list <- st_geometry_type(sf)
  non_point <- which(geometry_list %in% c("POINT", "MULTIPOINT"))
  if (length(non_point) > 0) {
    stop(
      "Géométrie autre que 'POINT' ou 'MULTIPOINT' détectée : '",
      paste0( unique(geometry_list[non_point]), collapse = "', '"), "'"
    )
  }
  
  # -- sécurité  : suppressiond des placettes assimilées aux formations
  formation_plot <- which(sf$NumPlac %in% c(0, 999))
  if (length(formation_plot) > 0) {
    tk_messageBox(
      type = "ok", 
      message = "Num\u00E9ros de placettes 0 et/ou 999 d\u00E9tect\u00E9s.\nCes placettes seront ignor\u00E9es (assimil\u00E9es aux formations PSDRF)", 
      icon = 'info'
    )
  }
  sf <- sf %>% filter(!NumPlac %in% c(0, 999))
  
  # -- détection des doublons
  # mise en forme de sf
  sf <- 
    sf %>%
    mutate(
      NumDisp = as.numeric(NumDisp), 
      NumPlac = as.character(NumPlac)
    ) %>%
    arrange(NumDisp, NumPlac) %>%
    distinct() # suppression des doublons de placettes (NumDip, NumPlac et coords identiques)
  
  # sécurité doublons coordonnées
  coords <- st_coordinates(sf)
  doublons_pos <-  which(duplicated(coords))
  if (length(doublons_pos) > 0) {
    doublons_pos <- c(
      doublons_pos, 
      which(duplicated(coords, fromLast = T))
    )
    doublons <- sf[doublons_pos,]
    doublons_msg_label <- paste0(
      "Attention, il y a ", length(doublons_pos), 
      " doublons d\u00E9tect\u00E9s dans le nouveau shape des placettes (coordonn\u00E9es L93 identiques \u00E0 0.1m pr\u00E8s)\nDispositifs concern\u00E9s : \n", 
      paste0(unique(doublons$NumDisp), collapse = ", "), 
      "\n\nLes doublons seront list\u00E9s dans le classeur Doublons_SIG.xlsx (dans le répertoire administrateur)"
    )
    doublons_msg <- tk_messageBox(type = "ok", message = doublons_msg_label)
    write.xlsx(doublons, file = file.path(repPSDRF, "Doublons_SIG.xlsx"))
  }
  ##### /\ #####
  
  
  ##### 3/ Ecriture du nouveau shape #####
  st_write(
    sf, 
    dsn = output_dir, 
    layer = layer_name, 
    driver = "ESRI Shapefile", 
    update = T, 
    quiet = T, 
    delete_layer = T
  )
  ##### /\ #####
  
  # -- message de fin
  msg <- tk_messageBox(
    type = "ok", 
    message = paste0("Fusion des shapes termin\u00E9e \u00E0 l'emplacement : ", dirsave), 
    caption = "Fin fusion shapes", 
    icon = 'info'
  )
}
