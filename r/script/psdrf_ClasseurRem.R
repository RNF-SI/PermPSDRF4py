# styles -----
# Construction des styles des différentes feuilles du classeur d'inventaire
# TODO : faire 1 seul style global sur lequel viennent se stacker d'autres styles
style_title1 <- createStyle(
  # police texte
  fontName = "Arial", fontSize = 12, 
  fontColour = "dodgerblue4", textDecoration = "bold", 
  # fond cellule
  fgFill = "tan1", 
  # bordure
  border =  "LeftBottomRight",
  # alignement
  valign = "top", halign = "center",
  # rotation et wrap
  textRotation = 90, wrapText = F
)
style_title2 <- createStyle(
  # police texte
  fontName = "Arial", fontSize = 12, 
  textDecoration = "bold", 
  # fond cellule
  fgFill = "mediumaquamarine", 
  # bordure
  border =  "LeftBottomRight",
  # alignement
  valign = "top", halign = "center",
  # rotation et wrap
  textRotation = 90, wrapText = F
)
style_title3 <- createStyle(
  # police texte
  fontName = "Arial", fontSize = 12, 
  textDecoration = "bold", 
  # fond cellule
  fgFill = "mediumaquamarine", 
  # bordure
  border =  "LeftBottomRight",
  # alignement
  valign = "center", halign = "center",
  # rotation et wrap
  textRotation = 0, wrapText = F
)
style_title4 <- createStyle(
  # police texte
  fontName = "Arial", fontSize = 12, 
  textDecoration = "bold", 
  # fond cellule
  fgFill = "lightgoldenrod", 
  # bordure
  border =  "LeftBottomRight",
  # alignement
  valign = "center", halign = "center",
  # rotation et wrap
  textRotation = 0, wrapText = F
)
style_general <- createStyle(
  # police texte
  fontName = "Arial", fontSize = 10, 
  # bordure
  border =  "LeftRight",
  # alignement
  valign = "center", halign = "center"
)
# style_general2 <- createStyle(
#   # police texte
#   fontName = "Arial", fontSize = 10, 
#   # bordure
#   border =  "LeftBottomRight",
#   # alignement
#   valign = "center", halign = "center"
# )
# separate_row avec stack ?
style_separate_medium_row <- createStyle(
  # bordure
  border = "Bottom", borderStyle = "medium"
)

styles_list <- c(
  style_title1, style_title2, style_title3, style_title4,
  style_general
)
names(styles_list) <- c(
  "style_title1", "style_title2", "style_title3", "style_title4",
  "style_general"
)
# load("wb_styles.Rdata") TODO


##### fonction pour construire la table share_styles_by_col #####
get_share_styles_by_col <- function(style_levels) {
  df <- tibble()
  
  for (i in 1:length(style_levels)) {
    # i=1 # debug
    style_level <- style_levels[i]
    style_level_num <- as.numeric( gsub("style_level_", "", names(style_level)) )
    
    tmp <-
      tibble(
        column_level = style_level_num,
        column_name = unlist(style_level),
        column_style = paste0("style_title", i)
      )
    
    df <- df %>% rbind(tmp)
  }
  
  # retour de la fonction get_share_styles_by_col
  return(df)
}

##### fonction pour obtenir styles share à partir de styles_share # TODO : à tester avec plusieurs feuilles #####
get_share_styles_by_sheet <- function(
  share_table, table_to_edit, var = NA
) {
  # share_table <- share_styles_by_col # debug
  # table_to_edit <- tmp # debug
  # var <- NA # debug
  
  # share_table3 <-  # debug : test si plusieurs styles enchevêtrés
  #   share_table %>% 
  #   mutate(
  #     column_position = match(column_name, names(table_to_edit)),
  #     start_row = 1,
  #     end_row = 1,
  #     styles = column_style
  #   ) %>% 
  #   filter(!is.na(column_position)) %>% 
  #   arrange(column_position)
  # share_table3 <- share_table3[10:20,] %>% 
  #   mutate(column_position = column_position + 13)
  
  # styles des titres
  share_table <- 
    share_table %>% 
    mutate(
      column_position = match(column_name, names(table_to_edit)),
      start_row = 1,
      end_row = 1,
      styles = column_style
    ) %>% 
    filter(!is.na(column_position)) %>% 
    arrange(column_position) %>% 
    # rbind(share_table3) %>%  # debug : test si plusieurs styles enchevêtrés
    mutate(
      level_update = ifelse(lag(column_level) > column_level, 1, 0),
      level_update = ifelse(is.na(level_update), 0, level_update),
      level_update = ifelse(level_update > 0, level_update + 1, level_update),
      level_update = cumsum(level_update),
      
      column_level = column_level + level_update,
      level_update = NULL
    ) %>% 
    group_by(column_level, styles, start_row, end_row) %>%
    # count(name = "column_level")
    #   summarise(column_level = cumsum(column_level))
    summarise(
      start_col = min(column_position, na.rm = T),
      end_col = max(column_position, na.rm = T)
    ) %>% 
    ungroup() %>% 
    mutate(
      gridExpand = TRUE,
      separate_var = NA
    )
  
  # rajout du style général
  share_style_general <- 
    share_table %>% 
    mutate(
      column_level = max(share_table$column_level) + 1,
      styles = "style_general",
      start_row = 2,
      end_row = dim(table_to_edit)[1] + 2, # au cas où dim(table_to_edit = 0 => alors start_row serait > end_row)
      start_col = 1,
      end_col = dim(table_to_edit)[2],
      separate_var = var
    ) %>% 
    distinct()
  
  share_table <- share_table %>% rbind(share_style_general)
  
  # retour de la fonction get_share_styles_by_sheet
  return(share_table)
}

##### fonction de mise en forme (du classeur "cadastre.xlsx" - meilleure version) #####
layout_wb <- function(
  wb, styles, styles_share, 
  style_separate_row, separate_all = F
) {
  # styles_share <- share_styles_by_sheet # debug
  
  ##### 1/ Tests de sécurité #####
  # -- sécurité : présence dans le wb des feuilles mentionnées dans styles_share
  # test
  all_wb_sheets <- sheets(wb)
  test_sheet <- 
    with(styles_share, which(!sheets %in% all_wb_sheets))
  
  # message
  if (length(test_sheet) > 0) {
    missing_sheets <- paste0(
      unique( styles_share$sheets[test_sheet] ), 
      collapse = ", "
    )
    stop(
      "Certaines feuilles de la table '", substitute(styles_share),
      "' n'existent pas dans le classeur excel \u00E0 mettre en forme : ",
      missing_sheets
    )
  }
  # -- sécurité : présence en arguments des styles mentionnés dans styles_share
  # test
  all_arg_styles <- names(styles_list)
  test_style <- 
    with(styles_share, which(!styles %in% all_arg_styles))
  
  # message
  if (length(test_style) > 0) {
    missing_styles <- paste0(
      unique( styles_share$styles[test_style] ), 
      collapse = ", "
    )
    stop(
      "Certains styles de la table '", substitute(styles_share),
      "' sont introuvables dans les arguments : ",
      missing_styles
    )
  }
  ##### /\ #####
  
  
  ##### 2/ Mise en forme du wb #####
  # -- liste des feuilles du wb
  sheet_name_list <- unique(styles_share$sheets)
  
  for (sheet_name in sheet_name_list) {
    # sheet_name <- sheet_name_list[1] # debug
    
    tmp_sheet <- styles_share %>% filter(sheets == sheet_name)
    # -- liste des styles
    style_name_list <- unique(tmp_sheet$styles)
    
    for (style_name in style_name_list) {
      # style_name <- style_name_list[2] # debug
      tmp_style <- tmp_sheet %>% filter(styles == style_name)
      
      # -- récupération du style
      style <- styles_list[[which(names(styles_list) == style_name)]]
      
      # -- ajout des styles aux différentes plages de cellules
      for (l in 1:dim(tmp_style)[1]) {
        # paramètres
        rows <- with(tmp_style[l, ], start_row:end_row)
        cols <- with(tmp_style[l, ], start_col:end_col)
        gridExpand <- tmp_style[l, ]$gridExpand
        sep_var <- tmp_style[l, ]$separate_var
        
        # ajout du style
        addStyle(wb, sheet_name, style, rows, cols, gridExpand)
      }
      
      # -- séparation des lignes à certains changements de valeur (possible uniquement si style == "style_general")
      if (!is.na(sep_var) && str_detect("style_general", style_name)) {
        df <- readWorkbook(wb, sheet_name)
        rows <- which(!duplicated(df[sep_var]))
        addStyle(
          wb, sheet_name, style_separate_row, 
          rows = c(rows[-1], dim(df)[1] + 1), 
          cols = 1:dim(df)[2], 
          gridExpand = T, stack = T
        )
        
        # TODO : à améliorer ? créer un argument pour all_separate dans table_share ?
        # -- séparation de toutes les lignes ?
        if (separate_all == T) {
          all_rows <- c(2:(dim(df)[1] + 1))
          all_rows <- all_rows[-(rows - 1)]
          addStyle(
            wb, sheet_name, 
            createStyle(
              # bordure
              border = "Bottom"
            ), 
            rows = all_rows, 
            cols = 1:dim(df)[2], 
            gridExpand = T, stack = T
          )
        }
      }
      
      # # -- widths et heights
      # removeColWidths(wb, sheet_name, cols)
      # removeRowHeights(wb, sheet_name, rows)
      # setColWidths(wb, sheet_name, cols, widths = "auto")
      # setRowHeights(wb, sheet_name, rows, heights = "auto")
      
    } # end of loop style_name_list
  } # end of loop sheet_name_list
  ##### /\ #####
  
  # retour de la fonction layout_wb
}


##### fonction de fusion des cellules #####
merge_cells <- function(
  wb, sheet, df, group, col
) {
  # df <- suivi_to_edit
  # group <- c("NumDisp", "Cycle") # debug
  # col <- "Strate" # debug
  
  # -- paramètres
  group_vars <- c(group, col)
  col_pos <- match(col, names(df))
  
  # -- positions des cellules à fusionner (min/max)
  merge_positions <- 
    df %>% 
    group_by_at(group_vars) %>% 
    # arrange(NumDisp) %>% 
    count() %>% 
    ungroup() %>% 
    mutate(
      max = cumsum(n) + 1,
      min = max - n + 1
    ) %>% 
    filter(n > 1)
  
  # -- fusion des cellules
  for (i in 1:dim(merge_positions)[1]) {
    print(i) # debug
    tmp <- merge_positions[i, ]
    mergeCells(wb, sheet, rows = c(tmp$min, tmp$max), cols = col_pos)
  }
  
  # retour de la fonction merge_cells
  # if (sav == T) {return(Table)}
}

##### fonction de mise à jour des feuilles pour une nouvelle saisie #####
drain_table <- function(
  df = NULL, num = NULL, last_cycle = NULL, 
  stack = FALSE, col = NULL
) {
  # initialisation
  df <- df %>% filter(NumDisp == num & Cycle == last_cycle)
  
  # sécurité
  if (dim(df)[1] >= 1) {
    
    # choix 1 = on ne garde qu'une ligne + on vide toutes les colonnes sauf NumDisp et Cycl
    if (stack == FALSE) {
      df <- 
        df %>% 
        head(1) %>% 
        mutate(Cycle = last_cycle + 1)
      df[, !names(df) %in% c("NumDisp", "Cycle")] <- NA
    }
    
    if (stack == TRUE) {
      # choix 2 (feuille Arbres) = on rajoute une table avec certaines colonnes vides et Cycle = last_cycle + 1
      # + on rajoute 15 lignes vides
      
      
      tmp <- df %>% mutate(Cycle = last_cycle + 1)
      empty <- tmp %>% distinct(NumDisp, NumPlac, Cycle, .keep_all = T)
      empty[, !names(empty) %in% c("NumDisp", "NumPlac", "Cycle")] <- NA
      empty <- empty[ rep( 1:dim(empty)[1], 15 ), ]
      
      # vide certaines colonnes
      tmp[, !names(tmp) %in% c("NumDisp", "Cycle", col)] <- NA
      
      df <- 
        df %>% 
        rbind(tmp) %>% 
        rbind(empty) %>% 
        arrange(NumDisp, NumPlac, NumArbre)
    }
  }
  
  # retour de la fonction drain_table
  return(df)
}

##### fonction psdrf_ClasseurRem #####

#' Préparation du fichier de remesure.
#' @description Edition d'un classeur Excel destiné à faciliter la saisie de la prochaine campagne de mesure.
#' Il permettra également d'ajouter les nouvelles données dans les archives de la forêt.
#' Une boîte de dialogue permet de sélectionner la réserve souhaitée.
#' Utilisation compatible avec Dendro2.
#'
#' @author Bruciamacchie Max, Demets Valentin
#'
#' @param repPSDRF = répertoire de travail
#' 
#' @importFrom dplyr arrange
#' @importFrom gWidgets2 gmessage
#' @importFrom dplyr %>%
#' @importFrom dplyr mutate
#' @importFrom dplyr select
#' @import tcltk
#' @import openxlsx
#' @import stringr
#' @export

psdrf_ClasseurRem <- function(repPSDRF) {
  # -- définition nulle des variables utilisées
  objects <- c(
    "Azimut", "Chablis", "Contact", "Cycle", 
    "DiamFin", "DiamIni", "DiamMed", 
    "Dispositifs", "Dist", "Essence", 
    "Haut", "HautV", "Id", "IdArbres", "Longueur", 
    "NumArbre", "NumDisp", "NumPlac", "StadeD", "StadeE", 
    "Strate", "ValArbres", "variable"
  )
  create_null(objects)

  # -- choix du répertoire de travail
  setwd(repPSDRF)
  
  # -- chargement des données
  load("Tables/psdrfDonneesBrutes.RData")
  load("Tables/psdrfCodes.RData")
  
  # -- initialisation
 ## Arbres <- merge(IdArbres,ValArbres)
 ## Arbres$IdArbre <- NULL

  # --- choix du dispositif
  # initialisation
  check_all_msg <-"Ecrire le classeur de remesure pour tous les dispositifs"
  df_list <- load("tables/psdrfDonneesBrutes.Rdata")
  disp_list <- 
    choose_disp(df_list, Dispositifs, check_all_msg) %>% 
    clean_names()
 
   # --  création de la barre de progression
  disp_num <- 
    str_sub(disp_list[1], str_locate(disp_list[1], "-")[, 2] + 1, -1)
  pb_title <- "Progression"
  pb_label <- paste0(
    "Edition des classeurs de remesures : 0\u0025 done - dispositif ", 
    disp_num, 
    " en cours."
  )
  pb <- tkProgressBar(pb_title, pb_label, 0, 100, width = 800)
  ##### / \ #####
  
  for (disp in disp_list) {
    ##### 2/ Préparation des tables #####
    # disp <- disp_list[80] #debug
    # -- gestion des noms et num du dispositif
    disp_num <- as.numeric(str_sub(disp, 1, str_locate(disp, "-")[, 1] - 1)) #changement2
    disp_name <- 
      with(Dispositifs, Nom[match(disp_num, NumDisp)])
    last_cycle <- get_last_cycle(df_list, disp)
    
    # ----- Sécurité si le dispositif n'est pas en archive (cf PermAFI - à voir si utile  => dans ce cas adpater FichesRem et PlansArbres ----- #
    
    # -- préparation des tables d'inventaire en tour (disp)
    # arbres
    cols = c(
      "NumDisp", "NumPlac", "NumArbre", 
      "Cycle", "Essence", "Azimut", "Dist"
    )
    arbres <- 
      IdArbres %>% 
      left_join(ValArbres, by = "IdArbre") %>% 
      # récupération des Observations - TODO : à garder dans afi_Calculs ?
      drain_table(
        disp_num, last_cycle, stack = TRUE, col = cols
      ) %>% 
      select(one_of(
        "NumDisp", "Cycle", "NumPlac", "NumArbre", 
        "Essence", "Azimut", "Dist", "Diam1", "Diam2", 
        "Type", "Haut", "HautV", "StadeD", "StadeE", 
        "Taillis", "Coupe", "Limite", "CodeEcolo", 
        "Observation"
      ))
    
    # bois mort au sol > 30
    bm_sup30  <- 
      BMSsup30 %>% 
      filter(NumDisp == disp) %>%
      select(one_of(
        "NumDisp", "NumPlac", "Cycle", "Id", "NumArbre", 
        "Essence", "Azimut", "Dist", "Orientation", 
        "DiamIni", "DiamFin", "DiamMed", "Longueur", 
        "Contact", "Chablis", "StadeD", "StadeE", 
        "Observation"
      )) %>% 
      drain_table(disp_num, last_cycle)
    
    # bois mort au sol < 30
    bm_lineaire <- Transect %>% drain_table(disp_num, last_cycle)
    
    # régénération
    reges <- 
      Reges %>% 
      drain_table(disp_num, last_cycle) %>%
      select(
        "NumDisp", "NumPlac", "Cycle", "SsPlac", 
        "Essence", "Recouv", "Class1", "Class2", "Class3", 
        "Taillis", "Abroutis", "Observation"
      )
    ##### /\ #####
    
    
    ##### 3/ Edition des classeurs de remesure #####
    # -- définition des niveaux de style
    # niveau 1
    style_level_1 <- c("NumDisp", "Cycle", "NumPlac", "NumArbre", "Id")
    
    # niveau 2
    style_level_2 <- c(
      "Transect", "Essence", "Azimut", "Dist", "Orientation", 
      "Diam", "Diam1", "Diam2", "DiamIni", "DiamMed", "DiamFin", 
      "Haut",  
      "Longueur", "Angle", "Contact", "Chablis", 
      "Recouv", "Class1", "Class2", "Class3", #"Total", 
      "Taillis", "Limite", "CodeEcolo", 
      "Type", "StadeE","StadeD", "Coupe", 
      "Abroutis", "Repere",  
      "Coeff", "DiamLim", "Date"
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
    table_list <- list( # TODO : nécessaire de garder arbres ? ou ne garder que Arbres ?
      arbres,
      bm_sup30,
      reges, 
      bm_lineaire
    )
    sheet_list <- c(
      "Arbres",
      "BMSsup30",
      "Rege",  
      "Transect"
    )
    wb <- createWorkbook()
    
    for (i in 1:length(table_list)) {
      # -- données et nom de la table
      tmp <- table_list[[i]]
      sheet <- sheet_list[i]
      print(sheet)
      
      # -- distribution des styles sur l'ensemble de la feuille à éditer
      # TODO ? : rajouter sécurité si on a une end_col > à une start_row (ex: colonne NumDisp positionnée au milieu)
      share_styles_by_sheet <- 
        get_share_styles_by_sheet(share_styles_by_col, tmp) %>% 
        mutate(sheets = sheet)
      
      # if (sheet == "Arbres") {
      #   # function pour ajouter des styles différents dans général ? TODO ?
      #   posArchive <- which(tmp$Cycle != last_cycle)
      #   posArchive <- posArchive + 1
      #   posNew <- which(tmp$Cycle == last_cycle) #(1:dim(tmp)[1])[-posArchive] #
      #   share_style_general_former <- 
      #     share_styles_by_sheet %>% 
      #     filter(str_detect("style_general", styles)) %>% 
      #     mutate(end_row)
      #   
      #   share_styles_by_sheet <- 
      #     share_styles_by_sheet
      #     filter(!str_detect("style_general", styles))
      # }
      
      # -- écriture des données dans le classeur
      addWorksheet(wb, sheet, gridLines = T)
      writeData(wb, sheet, tmp)
      
      # -- mise en forme
      layout_wb(
        wb, styles = styles_list, share_styles_by_sheet,
        style_separate_medium_row, separate_all = T
      )
      
      if (sheet %in% c("Arbres", "Trees")) { # TODO : à mettre plus haut dans share_styles_general ?
        posArchive <- which(tmp$Cycle != last_cycle)
        posArchive <- posArchive + 1
        posNew <- which(tmp$Cycle == last_cycle) #(1:dim(tmp)[1])[-posArchive] #
        
        addStyle(
          wb, sheet, style_former_value, rows = posArchive, cols = 1:dim(tmp)[2], 
          gridExpand = T, stack = T
        )
        addStyle(
          wb, sheet, style_new_value, rows = posNew + 1, cols = 1:dim(tmp)[2], 
          gridExpand = T, stack = T
        )
      }
      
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
      row_end <- if (dim(tmp)[1] > 0) dim(tmp)[1] + 1 else 2
      setRowHeights(wb, sheet, rows = 2:row_end, heights = "auto")
      
      # -- réduction en largeur des colonnes NumPlac et NumArbre
      pos_Thin1 <- which(names(tmp) %in% c("NumPlac", "PlotNum"))
      pos_Thin2 <- which(names(tmp) %in% c("NumArbre", "TreeNum"))
      if (length(pos_Thin1) > 0) {
        setColWidths(wb, sheet = sheet, cols = pos_Thin1, widths = 2.83)
      }
      if (length(pos_Thin2) > 0) {
        setColWidths(wb, sheet = sheet, cols = pos_Thin2, widths = 3.5)
      }
      
      # -- colonnes NumDisp et Cycle à cacher :
      pos_ToHide <- which(names(tmp) %in% c(
        "NumDisp", "Cycle"
      ))
      setColWidths(
        wb, sheet, cols = pos_ToHide, 
        hidden = rep(TRUE, length(pos_ToHide))
      )
      
      # -- commande pour figer les volets
      freezePane(wb, sheet, firstActiveRow = 2)
    } # end of loop 1:length(table_list)
    ##### /\ #####
    
    
    ##### 4/ Sauvegarde et écriture du classeur #####
      # -- répertoire de sauvegarde
      output_dir <- file.path("out", disp, "remesures/classeur")
      dir.create(output_dir, showWarnings = F, recursive = T)
      
      # chemin du fichier de sortie
      file_path <- file.path(output_dir, paste0(disp, "_remesure.xlsx")) 
      saveWorkbook(wb, file_path, overwrite = TRUE)
      

    # -- MAJ de la barre de progression
    info <- round(match(disp, disp_list) / length(disp_list) * 100)
    pb_label <- 
      paste0(
        "Edition des classeurs de remesures : ", 
        info, "\u0025 done - dispositif ", 
        disp_name, " \u00E9dit\u00E9."
      )
    pb_title <- paste0("Edition (", info, " \u0025)")
    info <- round(match(disp, disp_list) / length(disp_list) * 100)
    setTkProgressBar(
      pb, 
      info, 
      pb_title, 
      pb_label
    )
    ##### /\ #####
  } # end of loop disp_list
  
  # -- close barre de progression
  close(pb)
  
  # -- message de fin
  msg <- tk_messageBox(
    type = "ok", 
    message ="Ecriture du/des classeur(s) de remesure termin\u00E9e", 
    icon = "info"
  )
}