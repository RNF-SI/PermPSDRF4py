##### fonction pour tester si résultats par placettes vides #####
test_empty_plot_results <- function(df, var_results, admin) {
  # Sécurité : détection des résultats "vides" dans la table attributaire
  # initialisation
  disp_num <- unique(df$NumDisp)
  empty_values_df <- df %>% select("NumPlac", var_results)
  
  # détection des lignes contenant des valeurs vides
  empty_values_pos <- c()
  for (col in colnames(empty_values_df)) {
    empty_values_pos <- 
      c(empty_values_pos, which(is.na(empty_values_df[, col])) )
  }
  empty_values_pos <- unique(empty_values_pos)
  
  # mise en forme de la liste des placettes contenant des valeurs vides
  empty_values_plot <- with(empty_values_df, unique(NumPlac[empty_values_pos]))
  
  # warnings
  if (length(empty_values_plot) > 0) {
    if (length(empty_values_pos) == 1) {
      warning(
        paste0(
          "Il y a des r\u00E9sultats d'analyse vides pour la placette ", 
          empty_values_plot, 
          " du dispositif ", 
          with(admin, unique(Nom)), 
          " (placette pr\u00E9sente dans le shape initial mais sans r\u00E9sultats placettes au dernier passage)"
        ), 
        call. = FALSE, 
        immediate. = TRUE
      )
    } else {
      if (length(empty_values_plot) > 20) {
        warning(
          paste0(
            "Il y a des r\u00E9sultats d'analyse vides pour les placettes\n", 
            paste0(empty_values_plot[1:20], collapse = ", "), "...", 
            "\ndu dispositif ", 
            with(admin, unique(Nom[NumDisp == disp_num])), 
            " (placettes pr\u00E9sentes dans le shape initial mais sans r\u00E9sultats placettes au dernier passage)"
          ), 
          call. = FALSE, 
          immediate. = TRUE
        )
      } else {
        warning(
          paste0(
            "Il y a des r\u00E9sultats d'analyse vides pour les placettes\n", 
            paste0(empty_values_plot, collapse = ", "), 
            "\ndu dispositif ", 
            with(admin, unique(Nom[NumDisp == disp_num])), 
            " (placettes pr\u00E9sentes dans le shape initial mais sans r\u00E9sultats placettes au dernier passage)"
          ), 
          call. = FALSE, 
          immediate. = TRUE
        )
      }
    }
  }
  
  # retour de la fonction test_empty_plot_results
  return(df)
}

##### fonction pour tester si coordonnées placettes vides #####
test_empty_plot_coords <- function(df, admin) {
  # Sécurité : détection des placettes sans localisation
  # initialisation
  disp_num <- unique(df$NumDisp)
  empty_coords_df <- df
  
  # détection des lignes contenant des valeurs vides
  empty_coords_pos <- which(st_is_empty(df))
  
  # mise en forme de la liste des placettes contenant des valeurs vides
  empty_coords_plot <- with(empty_coords_df, unique(NumPlac[empty_coords_pos]))
  
  # warnings
  if (length(empty_coords_plot) > 0) {
    if (length(empty_coords_plot) == 1) {
      warning(
        paste0(
          "La placette ", 
          empty_coords_plot, 
          " du dispositif ", 
          with(admin, unique(Nom[NumDisp == disp_num])), 
          " n'a pas de coordonnées renseignées dans le shape initial.
          \nLes r\u00E9sultats d'analyse pour cette placette non localis\u00E9e ne figureront pas dans les shapes de r\u00E9sultats."
        ), 
        call. = FALSE, 
        immediate. = TRUE
      )
    } else {
      if (length(empty_coords_plot) > 20) {
        warning(
          paste0(
            "Les placettes :\n", 
            paste0(empty_coords_plot[1:20], collapse = ", "), "...", 
            "\ndu dispositif ", 
            with(admin, unique(Nom[NumDisp == disp_num])), 
            " n'ont pas de coordonnées renseignées dans le shape initial.
            \nLes r\u00E9sultats d'analyse pour les placettes non localis\u00E9es ne figureront pas dans les shapes de r\u00E9sultats."
          ), 
          call. = FALSE, 
          immediate. = TRUE
        )
      } else {
        warning(
          paste0(
            "Les placettes :\n", 
            paste0(empty_coords_plot, collapse = ", "), 
            "\ndu dispositif ", 
            with(admin, unique(Nom[NumDisp == disp_num])), 
            " n'ont pas de coordonnées renseignées dans le shape initial.
            \nLes r\u00E9sultats d'analyse pour les placettes non localis\u00E9es ne figureront pas dans les shapes de r\u00E9sultats."
          ), 
          call. = FALSE, 
          immediate. = TRUE
        )
      }
    }
    # enlève les placettes non localisées
    df <- df %>% filter(NumPlac != empty_coords_plot)
  }
  
  # retour de la fonction test_empty_plot_coords
  return(df)
}

##### fonction de vérification du sf #####
# contrôle : 1/ présence des colonnes NumDisp et NumPlac
#            2/ valeurs vides dans les colonnes NumDisp et NumPlac
#            3/ coordonnées vides ?
check_sf <- function(sf) {
  # intitulé recherchés par défaut
  NumDisp_label <- "NumDisp"
  NumPlac_label <- "NumPlac"
  
  # ----- 1/ contrôle des colonnes NumDisp et NumPlac -----
  if (!NumDisp_label %in% names(sf)) {
    # intitulé
    title_msg <- paste0(
      str_wrap("L'intitulé de colonne pour les numéros de dispositif n'est pas reconnu dans le fichier", 70), 
      " ", basename(file_path_sans_ext(sf_path)), 
      " ('", NumDisp_label, "' recherché).\n\n               Choisissez l'attribut désignant NumDisp"
    )
    
    # choix
    choices_msg <- 
      names(sf)[!names(sf) %in% c(NumDisp_label, NumPlac_label, "geometry")]
    # sécurité sur les choix
    if (length(choices_msg) == 0) stop("Plus aucun attribut de colonne disponible !")
    
    # fenêtre de dialogue
    NumDisp_label <- tk_select.list( # NumDisp_label : NumDisp0 anciennement
      title = title_msg, 
      choices = choices_msg, 
      multiple = F
    )
  } else if (!NumPlac_label %in% names(sf)) {
    # intitulé
    title_msg <- paste0(
      str_wrap("L'intitulé de colonne pour les numéros de placettes n'est pas reconnu dans le fichier", 70), 
      " ", basename(file_path_sans_ext(sf_path)), 
      " ('", NumPlac_label, "' recherché).\n\n               Choisissez l'attribut désignant NumPlac"
    )
    
    # choix
    choices_msg <- 
      names(sf)[!names(sf) %in% c(NumDisp_label, NumPlac_label, "geometry")]
    # sécurité sur les choix
    if (length(choices_msg) == 0) stop("Plus aucun attribut de colonne disponible !")
    
    # fenêtre de dialogue
    NumPlac_label <- tk_select.list( # NumPlac_label : NumPlac0 anciennement
      title = title_msg, 
      choices = names(sf), 
      multiple = F
    )
  }
  
  sf <- 
    sf %>% 
    select(NumDisp_label, NumPlac_label) %>% 
    rename(
      "NumDisp"= NumDisp_label,
      "NumPlac"= NumPlac_label
    )
  
  # ----- 2/ contrôle de valeurs vides dans les colonnes NumDisp et NumPlac -----
  empty_pos <- with(sf, which(is.na(NumDisp) | is.na(NumPlac)))
  if (length(empty_pos) > 0) {
    stop(
      "Il y a des valeurs (", 
      length(empty_pos),
      ") vides dans les colonnes désignant le(s) numéro(s) de dispositif et les numéros de placettes"
    )
  }
  
  # ----- 3/ contrôle de geometry vides ----
  empty_pos <- which(st_is_empty(sf))
  if (length(empty_pos) > 0) {
    stop(
      "Il y a des placettes (", 
      length(empty_pos),
      ") non localisées"
    )
  }
  
  # ----- 4/ table finale -----
  sf <- 
    sf %>% 
    mutate(
      NumDisp = as.numeric(NumDisp), 
      NumPlac = as.character(NumPlac)
    )
  
  # retour de la fonction check_sf
  return(sf)
}

##### fonction choix du shape des placettes #####
read_shp <- function() {
  # -- choix des fichiers
  all_sf_path <- tk_choose.files( # sf_list = ListShp anciennement
    caption = "Choix du/des shape(s) des placettes", 
    multi = T, 
    filters = matrix(c("fichier shape", ".shp"), 1, 2, byrow = T)
  )
  # all_sf_path <- file.path(repPSDRF, "data/PSDRF_extract/SIG/Vecteurs/Placettes/Plac_Chalmessin_L93.shp") # debug
  
  # -- lecture des shapes
  all_sf <- c()
  # barre de progression
  pb <- tkProgressBar(
    title = "Progression", 
    label = "Lecture des shapes de placettes en cours... (%)", 
    min = 0, max = 100, width = 500
  )
  for (sf_path in all_sf_path) {
    # chemin d'accès du fichier
    # sf_path <- all_sf_path[1] # debug
    print(
      paste0(
        "Lecture du shape : ", basename(file_path_sans_ext(sf_path))
      )
    )
    sf <- st_read(
      sf_path,
      stringsAsFactors = FALSE, 
      quiet = T
    ) %>% 
      st_transform(crs = 2154) # reprojette en L93
    # TODO : ajouter sécurité sur le système de projection ? -> st_crs
    
    # vérification des colonnes
    sf <- check_sf(sf)
    
    # rassemble les données
    all_sf <- rbind(all_sf, sf)
    info <- round(match(sf_path, all_sf_path) / length(all_sf_path) * 100)
    setTkProgressBar(
      pb, value = info, 
      title = paste0("Lecture (", info, " %)"), 
      label = paste0("Lecture des shapes de placettes en cours : ", info, "% done")
    )
  } # end of all_sf_path loop
  close(pb)
  
  # -- retour de la fonction read_shp
  return(all_sf)
}

#' Jonction des tables attributaires avec le shape placettes.
#' @description La fonction récupère les data.frames construits à l'échelle des placettes
#' pour faire la jonction des données dendrométriques (afiPlaFpied), de la composition en essence
#' (afiPlaFpiedArbresVEssReg) et des données de bois mort (afiPlaBM). Elle facilite la création de cartes thématiques
#' @param repPSDRF = répertoire de travail
#' @return La fonction construit le shape SPDFPlacettes.shp dans le dossier SIG/Vecteurs.
#' @import tools
#' @import tcltk
#' @importFrom rgdal readOGR
#' @importFrom sp coordinates<-
#' @importFrom sp proj4string<-
#' @importFrom sp proj4string
#' @importFrom rgdal writeOGR
#' @author Bruciamacchie Max
#' @export

psdrf_ShapesPlac <- function(repPSDRF) {
  # -- définition nulle des variables utilisées
  objects <- c(
    "Cat", "Cycle", "DF", "Dictionary_DF", "DIR", "Dispositifs", 
    "Emplacement", "EssReg", "NumDisp", "NumPlac", "Plac_NA2", "Population", 
    "psdrfPlaFpied_", "psdrfPlaFpied_Cat", "psdrfPlaFpied_EssReg", "TabPla"
    )
  create_null(objects)
  
  # --- choix du répertoire de travail --- ####
  setwd(repPSDRF)
  
  # -- chargement des données
  load("tables/psdrfDonneesBrutes.Rdata")
  load("tables/psdrfCodes.Rdata")
  load("tables/psdrfTablesElaboreesPlac.Rdata")
  for(i in 1:length(TabPla)) {assign(names(TabPla)[i], TabPla[[i]])}
  
  # -- lecture du/des shape(s) des placettes
  sf <- read_shp()
  
  # -- choix du dispositif
  # initialisation
  check_all_msg <- "S\u00E9lectionner tous les dispositifs"
  df_list <- names(TabPla)
  disp_list <- 
    choose_disp(df_list, Dispositifs, check_all_msg, df_2_test = sf) #A verifier df_2_test = NULL
  ##### / \ #####
  
  # ----- Paramétrage des sorties SIG -----
  # --- Définition dossier sortie vecteurs :
  # --- Liste des tables à écrire :
  List_DF <- c(
    "psdrfPlaTot_", "psdrfPlaTot_EssReg", "psdrfPlaTot_Cat",
    "psdrfPlaFpied_", "psdrfPlaFpied_EssReg", "psdrfPlaFpied_Cat",
    "psdrfPlaTaillis_", "psdrfPlaBM_"
  )
  
  # --- Lecture des populations et des attributs
  df_SETTINGS <- data.frame(DF = List_DF, stringsAsFactors = F)
  df_SETTINGS <-
    df_SETTINGS %>%
    mutate(
      Population = str_sub(DF, 9, str_locate(DF, "_")[, 1] - 1), 
      Attributs = str_sub(DF, str_locate(DF, "_")[, 1] + 1, - 1), 
      DIR = "Global", 
      DIR = ifelse(str_detect(DF, "Cat"), "Structure", DIR), 
      DIR = ifelse(str_detect(DF, "EssReg"), "Composition", DIR), 
      DIR = ifelse(str_detect(DF, "Essence"), "Cat\u00E9gories_de_bois", DIR)
    )
  # sécurité : présence de toutes les tables nécessaires  l'édition des résultats
  missing_df <- with(df_SETTINGS, which(!DF %in% names(TabPla)))
  if (length(missing_df) > 0) {
    stop(
      "Il manque des tables de résultats par placettes : ", 
      paste0(df_SETTINGS$DF[missing_df], collapse = ", ")
    )
  }
  ##### / \ #####
  
  
  ##### 2/ Ecriture des résultats #####
  # --- Distinction entre les NumDisp :
  for (disp in disp_list) {
    # disp <- disp_list[1] # debug
    # -- gestion des noms et num du dispositif
    disp_num <- as.numeric(str_sub(disp, 1, str_locate(disp, "-")[, 1] - 1))
    disp_name <- 
      str_sub(disp, str_locate(disp, "-")[, 2] + 1, -1) %>% 
      clean_names()
    
    # -- distinction entre les tables de résultats
    for (i in 1:dim(df_SETTINGS)[1]) {
      cat("... table de r\u00E9sultats :", df_SETTINGS$DF[i], "\n")
      # i <- 1 # debug
      # --- Création du sous-répertoire de sauvegarde des données :
      # sav_DIR1 <- file.path(repAFI, "out", df_SETTINGS$DIR[i])
      # dir.create(sav_DIR1, showWarnings = F, recursive = T)
      
      # --- sécurité : test si les résultats placettes existent et sont non vides
      if (!exists(df_SETTINGS$DF[i])) {
        stop(paste0("the table ", df_SETTINGS$DF[i], " doesn't exist"))
      }
      if (dim( get(df_SETTINGS$DF[i]) )[1] == 0) {
        stop(paste0("the table ", df_SETTINGS$DF[i], " is empty"))
      }
      
      # --- sélection des données : filtre des résultats et des shapes
      # table de résultats
      df <-
        get(df_SETTINGS$DF[i]) %>%
        filter(NumDisp == disp_num & Cycle == max(Cycle))
      
      # shape(s) des placettes
      coords <- sf %>% filter(NumDisp == disp_num)
      
      # -- numéro du dernier cycle
      last_cycle <- unique(df$Cycle)
      # --- attribut(s)
      var <- df_SETTINGS$Attributs[i]
      # --- population
      pop <- df_SETTINGS$Population[i]
      
      # --- création des shapes pour les différents résultats d'analyse
      # variables de résultats d'analyse
      var_results <- c(
        "Nha", "Gha", "Vha", "VhaIFN", "AcctG", "AcctGper", "AcctV", "AcctVper", 
        "VcHa", "VpHa", "Gain", "Gainper"
      )
      var_results <- var_results[which(var_results %in% names(df))]
      
      # --- Rajout coordonnées
      df1 <- 
        coords %>% 
        full_join(df, by = c("NumDisp", "NumPlac"))
      # sécurité : résultats vides | coordonnées vides -> exemple grand ventron
      df1 <- test_empty_plot_results(df1, var_results, Dispositifs)
      df1 <- test_empty_plot_coords(df1, Dispositifs)
      
      
      # ----- Création et enregistrement des shapes ----- #
      sav_DIR1 <- file.path(
        repPSDRF, "out", 
        paste0(disp_num, "-", disp_name), 
        "SIG", df_SETTINGS$DIR[i]
      )
      if (var != "") {
        # création répertoire de sauvegarde
        sav_DIR2 <- file.path(sav_DIR1, pop)
        dir.create(sav_DIR2, showWarnings = F, recursive = T)
        
        # Mise en colonne (déploiement des résultats par essences ou par catégories)
        # variables id :
        vect_Regroup <- unique(c("NumDisp", "NumPlac", "Cycle", var))#, names(Coords)))
        
        for (vr in var_results) {
          # print(vr) # debug
          df2 <-
            df1 %>%
            select(vect_Regroup, vr, "geometry") %>%
            spread(var, vr) %>%
            select(-one_of("<NA>")) %>%
            mutate(Cycle = last_cycle)
          
          # nom de la couche
          layer_NAME <- paste0("Plac_", vr, "_", paste0(var, collapse = ""), "_L93")
          
          # écriture du shape
          st_write(
            df2, 
            dsn = sav_DIR2, 
            layer = layer_NAME, 
            driver = "ESRI Shapefile", 
            update = T, 
            quiet = T, 
            delete_layer = T
          )
        }
      } else {
        # création répertoire de sauvegarde
        dir.create(sav_DIR1, showWarnings = F, recursive = T)
        
        # Nom couche
        layer_NAME <- paste0("Plac_", pop, "_L93")
        
        # écriture du shape
        st_write(
          df1, 
          dsn = sav_DIR1, 
          layer = layer_NAME, 
          driver = "ESRI Shapefile", 
          update = T, 
          quiet = T, 
          delete_layer = T
        )
      }
    } # end of loop 1:dim(df_SETTINGS)[1]
  } # end of loop disp_list
  
  # -- message de fin
  msg <- tk_messageBox(
    type = "ok", 
    message = "Edition des shapes de r\u00E9sultats termin\u00E9e", 
    icon = "info"
  )
}
##### Fin A CONSERVER PSDRF
#   # --- #
#   Liste <- sort(unique(placettes_SHP$NumDisp))
#   ListNom <- Dispositifs$Nom[match(Liste,Dispositifs$NumDisp)]
# 
#   # --- Sécurité : données présentes dans la base de données
#   if (length(Liste) > 1) {
#     Liste <- paste0(Liste,"-", ListNom)
#     Msg_AllCheck <- "S\u00E9lectionner tous les dispositifs"
#     Liste <- c(Msg_AllCheck,Liste)
#     ListDisp <- tk_select.list(as.character(Liste), multiple = T,
#                                title = "Choisir un ou plusieurs dispositifs")
#     # --- #
#     if (is.element(Msg_AllCheck,ListDisp)) {
#       ListDisp=Liste[!Liste %in% Msg_AllCheck]
#     }
#     ListChoix <- str_sub(ListDisp,1,
#                         str_locate(ListDisp,"-")[,1]-1)
#     placettes_SHP <- placettes_SHP[placettes_SHP$NumDisp %in% ListChoix,]
#   } else {
#     ListDisp <- paste0(Liste,"-", ListNom)
#   }
#   # --- # Vérification que les données de Liste (shp) sont bien dans la base de données (shp)
#   ListDisp_Tables <- c()
#   for (i in 1:length(TabPla)) {
#     ListDisp_Tables <- c(ListDisp_Tables, TabPla[[i]]$NumDisp)
#   }
#   ListDisp_Tables <- unique(ListDisp_Tables)
#   pos <- which(!is.element(str_sub(ListDisp,1,str_locate(ListDisp,"-")[,1]-1),
#                            ListDisp_Tables))
#   if (length(pos) > 0) {
#     tk_messageBox(type="ok",
#                   message=paste0("Erreur : aucun r\u00E9sultat d'inventaire retrouv\u00E9 pour les dispositifs :\n",
#                                  "\n",
#                                  paste0(ListDisp[pos],collapse=",\n"),
#                                  ".\n\nV\u00E9rifier que les donn\u00E9es d'inventaire ont bien \u00E9t\u00E9 import\u00E9es."))
#     stop(paste0("Erreur : aucun r\u00E9sultat d'inventaire retrouv\u00E9 pour les dispositifs :\n",
#                 "\n",
#                 paste0(ListDisp[pos],collapse=",\n"),
#                 ".\n\nV\u00E9rifier que les donn\u00E9es d'inventaire ont bien \u00E9t\u00E9 import\u00E9es."))
#   }
# 
#   placettes_DF <- cbind(placettes_SHP@data, placettes_SHP@coords)
#   for (disp in ListDisp) {
#     # Répertoire
#     Choix <- as.numeric(str_sub(disp, 1, str_locate(disp, "-")[,1]-1)) #changement2
#     Name <- str_sub(disp, str_locate(disp, "-")[,2]+1, -1)
#     Name_rep <- gsub(" ", "", Name, fixed = T)
#     Name_rep <- gsub("'", "", Name_rep, fixed = T)
#     Name_rep <- str_replace_all(Name_rep, "\u00EA", "e")
#     Name_rep <- str_replace_all(Name_rep, "\u00E2", "a")
#     Name_rep <- str_replace_all(Name_rep, "\u00E9", "e")
#     Name_rep <- str_replace_all(Name_rep, "\u00E8", "e")
#     Name_rep <- str_replace_all(Name_rep, "\u00FB", "u")
#     Name_rep <- str_replace_all(Name_rep, "\u00EE", "i")
#     Name_rep <- str_replace_all(Name_rep, "\u00F4", "o")
# 
#     dir.create(paste0("Out/",Choix,"-",Name_rep), showWarnings = F)
#     dir.create(paste0("Out/",Choix,"-",Name_rep,"/SIG"), showWarnings = F)
#     dir.create(paste0("Out/",Choix,"-",Name_rep,"/SIG/Vecteurs"), showWarnings = F)
#     # Répertoire sauvegarde shapes "résultats globaux"
#     repGlobal_SIG <- paste0("Out/",Choix,"-",Name_rep,"/SIG/Vecteurs/GlobalForets")
#     dir.create(repGlobal_SIG, showWarnings = F)
#     # Répertoire sauvegarde shapes "résultats par composition"
#     repCompo_SIG <- paste0("Out/",Choix,"-",Name_rep,"/SIG/Vecteurs/parComposition")
#     dir.create(repCompo_SIG, showWarnings = F)
#     # Répertoire sauvegarde shapes "résultats par catégories"
#     repCat_SIG <- paste0("Out/",Choix,"-",Name_rep,"/SIG/Vecteurs/parCategories")
#     dir.create(repCat_SIG, showWarnings = F)
# 
#     # sous-ensemble placettes
#     plot <- filter(placettes_DF,
#                    NumDisp==Choix) %>% 
#       dplyr::distinct(NumDisp,NumPlac,.keep_all=T) %>% 
#       # mutate(NumDisp=as.numeric(NumDisp),
#       #        NumPlac=as.character(NumPlac),
#       #        coords.x1=as.numeric(coords.x1),
#       #        coords.x2=as.numeric(coords.x2))
#       arrange(NumDisp,NumPlac)
#  
#     
#   # --- Ecriture des résultats par ensembles (sans caractéristiques) --- ####
#   # ----- Bois vivant total
#   tab <- filter(psdrfPlaTot_,
#                 NumDisp == Choix)
#     CoucheDendro <- merge(plot, tab, by=c("NumDisp","NumPlac"), all.x=T)
#   Ecriture(CoucheDendro, repGlobal_SIG, "ArbresVivants")
#   
#   # ----- Bois vivant franc-pied
#   tab <- filter(psdrfPlaFpied_,
#                 NumDisp == Choix)
#   CoucheDendro <- merge(plot, tab, by=c("NumDisp","NumPlac"), all.x=T)
#   Ecriture(CoucheDendro, repGlobal_SIG, "VivantFutaie")
#   
#   # ----- Bois vivant Taillis
#   tab <- filter(psdrfPlaTaillis_,
#                 NumDisp == Choix)
#   CoucheDendro <- merge(plot, tab, by=c("NumDisp","NumPlac"), all.x=T)
#   Ecriture(CoucheDendro, repGlobal_SIG, "VivantTaillis")
#   
#   # ----- Bois mort
#   tab <- filter(psdrfPlaBM_,
#                 NumDisp == Choix)
#   CoucheDendro <- merge(plot, tab, by=c("NumDisp","NumPlac"), all.x=T)
#   Ecriture(CoucheDendro, repGlobal_SIG, "BoisMort")
# 
#   
#   # --- Ecriture des résultats par ensembles et par catégories de diamètre #####
#   # ----- Gha
#   tab <- filter(psdrfPlaTot_EssReg,
#                 NumDisp == Choix) # Attention pas de distinction perches et précomptables
#   tab <- dcast(tab,  NumDisp + NumPlac + Cycle ~ EssReg, value.var="Gha", na.rm=T)
#   names(tab)[4:dim(tab)[2]] <- paste(names(tab[4:dim(tab)[2]]),"Gha",sep="_")
#   
#   CoucheCompoGha <- merge(plot, tab, all.x=T)
#   Ecriture(CoucheCompoGha, repCompo_SIG, "CoucheCompoGha")
#   
#   # ----- Vha
#   tab <- filter(psdrfPlaTot_EssReg,
#                 NumDisp == Choix)
#   tab <- dcast(tab,  NumDisp + NumPlac + Cycle ~ EssReg, value.var="Vha", na.rm=T)
#   names(tab)[4:dim(tab)[2]] <- paste(names(tab[4:dim(tab)[2]]),"Vha",sep="_")
#   CoucheCompoVha <- merge(plot, tab, all.x=T)
#   CoucheCompoVha[is.na(CoucheCompoVha)] <- 0
#   Ecriture(CoucheCompoVha, repCompo_SIG, "CoucheCompoVha")
#   
#   # ----- Nha
#   tab <- filter(psdrfPlaTot_EssReg,
#                 NumDisp == Choix)
#   tab <- dcast(tab,  NumDisp + NumPlac + Cycle ~ EssReg, value.var="Nha", na.rm=T)
#   names(tab)[4:dim(tab)[2]] <- paste(names(tab[4:dim(tab)[2]]),"Nha",sep="_")
#   
#   CoucheCompoNha <- merge(plot, tab, all.x=T)  # , by=c("NumDisp","NumPlac")
#   Ecriture(CoucheCompoNha, repCompo_SIG, "CoucheCompoNha")
#   
#   
#   # --- Ecriture des résultats par ensembles et par essences ####
#   # ----- Gha
#   tab <- filter(psdrfPlaTot_Cat,
#                 NumDisp == Choix)
#   tab <- dcast(tab,  NumDisp + NumPlac + Cycle ~ Cat, value.var="Gha", na.rm=T)
#   names(tab)[4:dim(tab)[2]] <- paste(names(tab[4:dim(tab)[2]]),"Gha",sep="_")
#   
#   CoucheCatGha <- merge(plot, tab, all.x=T) #, by=c("NumDisp","NumPlac")
#   Ecriture(CoucheCatGha, repCat_SIG, "CoucheCatGha")
#   
#   # ----- Vha
#   tab <- filter(psdrfPlaTot_Cat,
#                 NumDisp == Choix)
#   tab <- dcast(tab,  NumDisp + NumPlac + Cycle ~ Cat, value.var="Vha", na.rm=T)
#   names(tab)[4:dim(tab)[2]] <- paste(names(tab[4:dim(tab)[2]]),"Vha",sep="_")
# 
#   CoucheCatVha <- merge(plot, tab, all.x=T) #, by=c("NumDisp","NumPlac")
#   CoucheCatVha[is.na(CoucheCatVha)] <- 0 #changement
#   Ecriture(CoucheCatVha, repCat_SIG, "CoucheCatVha")
#   
#   # ----- Nha
#   tab <- filter(psdrfPlaTot_Cat,
#                 NumDisp == Choix)
#   tab <- dcast(tab,  NumDisp + NumPlac + Cycle ~ Cat, value.var="Nha", na.rm=T)
#   names(tab)[4:dim(tab)[2]] <- paste(names(tab[4:dim(tab)[2]]),"Nha",sep="_")
# 
#   CoucheCatNha <- merge(plot, tab, all.x=T) #, by=c("NumDisp","NumPlac")
#   Ecriture(CoucheCatNha, repCat_SIG, "CoucheCatNha")
#   }
#   tk_messageBox(type="ok",
#                 message="Edition des shapes de r\u00E9sultats par placettes termin\u00E9e",
#                 icon="info")
# }