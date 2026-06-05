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
  fgFill = "lightgoldenrod", 
  # bordure
  border =  "LeftBottomRight",
  # alignement
  valign = "center", halign = "center",
  # rotation et wrap
  textRotation = 90, wrapText = F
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
# ----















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
  share_table, table_to_edit, var = NULL
) {
  # styles des titres
  share_table <- 
    share_table %>% 
    mutate(
      column_position = match(column_name, names(table_to_edit)),
      start_row = 1,
      end_row = 1,
      styles = column_style
    ) %>% 
    group_by(styles, start_row, end_row) %>% 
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
      styles = "style_general",
      start_row = 2,
      end_row = dim(table_to_edit)[1] + 1,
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
    style_name_list <- tmp_sheet$styles
    
    for (style_name in style_name_list) {
      # style_name <- style_name_list[1] # debug
      tmp_style <- tmp_sheet %>% filter(styles == style_name)
      
      # -- récupération du style
      style <- styles_list[[which(names(styles_list) == style_name)]]
      
      # -- paramètres
      rows <- with(tmp_style, start_row:end_row)
      cols <- with(tmp_style, start_col:end_col)
      gridExpand <- tmp_style$gridExpand
      sep_var <- tmp_style$separate_var
      
      # -- ajout du style
      addStyle(wb, sheet_name, style, rows, cols, gridExpand)
      
      # -- séparation des lignes à certains changements de valeur
      if (!is.na(sep_var)) {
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

#' Edition du tableau de suivi du PSDRF (à insérer dans le classeur psdrfListes.xlsx)
#' @description Fonction générant un classeur excel contenant une feuille "Suivi".
#' Cette feuille utilise les élements de la base PSDRF, ainsi que des éléments non automatiques, pour
#' établir un suivi des dispositifs PSDRF.
#'
#' @return La fonction renvoie un classeur excel "EditSuivi.xlsx" dans le dossier Excel du répertoire
#' administrateur.
#'
#' @param repPSDRF = répertoire de travail
#'
#' @author Demets Valentin
#' @importFrom dplyr arrange
#' @importFrom dplyr distinct
#' @importFrom dplyr filter
#' @importFrom dplyr full_join
#' @importFrom dplyr group_by
#' @importFrom dplyr left_join
#' @importFrom dplyr mutate
#' @importFrom dplyr select
#' @importFrom dplyr summarise
#' @importFrom dplyr ungroup
#' @importFrom openxlsx addStyle
#' @importFrom openxlsx addWorksheet
#' @importFrom openxlsx createStyle
#' @importFrom openxlsx createWorkbook
#' @importFrom openxlsx mergeCells
#' @importFrom openxlsx removeColWidths
#' @importFrom openxlsx removeRowHeights
#' @importFrom openxlsx saveWorkbook
#' @importFrom openxlsx setColWidths
#' @importFrom openxlsx setRowHeights
#' @importFrom openxlsx writeData
#' @importFrom reshape2 dcast
#' @importFrom reshape2 melt
#' @export

psdrf_EditSuivi <- function(repPSDRF) {
  # -- définition nulle des variables utilisées
  objects <- c(
    "Cat", "Cycle", "DF", "Dictionary_DF", "DIR", "Dispositifs", 
    "Emplacement", "EssReg", "NumDisp", "NumPlac", "Plac_NA2", "Population", 
    "psdrfPlaFpied_", "psdrfPlaFpied_Cat", "psdrfPlaFpied_EssReg", "TabPla"
  )
  create_null(objects)
  
  ##### 1/ Initialisation #####
  # --- choix du répertoire de travail --- ####
  setwd(repPSDRF)
  
  # -- chargement des données d'inventaire :
  load("tables/psdrfCodes.Rdata")
  load("tables/psdrfDonneesBrutes.Rdata")
  ##### /\ #####
  
  
  ##### 2/ Import des données de suivi #####
  # -- lecture du/des shape(s) des placettes
  sf <- read_shp() %>% st_set_geometry(NULL) %>% select(NumDisp) %>% mutate(SIG = 1)
  
  # -- liste des dispositifs détectés dans le SIG :
  disp_SIG_list <- unique(sf$NumDisp)
  
  # -- import du classeur de formations
  # choix du fichier
  file_Formations <- tk_choose.files(
    caption = "Choix du fichier de suivi des formations PSDRF", 
    multi = F, 
    filters = matrix(c("Classeur Excel 2007", ".xlsx"), 1, 2, byrow = T)
  )
  # lecture du fichier de formations
  formations <- 
    read.xlsx(file_Formations) %>%
    rename(
      "Hote_Formation" = "H\u00F4te_Formation", 
      "Annee_Formation" = "Ann\u00E9e"
    ) %>%
    select(
      Id_Formation, Hote_Formation, NumDisp, 
      Cycle, Annee_Formation, Formation_Dendro
    )
  
  # -- liste des dispositifs en mémoire
  disp_in_data <- 
    Placettes %>% 
    select(NumDisp, Cycle, Strate) %>% 
    distinct(.keep_all = T) %>% 
    mutate(Data_State = 1)
  
  # -- liste des références de codifications écologiques en mémoire
  ecocodes_ref_by_disp <- 
    IdArbres %>% 
    left_join(ValArbres, by = "IdArbre") %>%
    left_join(
      Placettes[, c("NumDisp", "NumPlac", "Cycle", "Strate")], 
      by = c("NumDisp", "NumPlac", "Cycle")
    ) %>%
    filter(!is.na(Ref_CodeEcolo)) %>%
    select(NumDisp, Cycle, Strate, Ref_CodeEcolo) %>%
    distinct(NumDisp, Cycle, Strate, Ref_CodeEcolo) %>%
    arrange(NumDisp, Cycle, Strate, Ref_CodeEcolo) %>%
    group_by(NumDisp, Cycle, Strate) %>% 
    summarise(Ref_CodeEcolo = paste0(Ref_CodeEcolo, collapse = "/")) %>% 
    ungroup()
  ##### /\ #####
  
  
  ##### 3/ construction de la table de suivi #####
  suivi_to_edit <- 
    Placettes %>% 
    # élimine les placettes vides
    filter(!is.na(NumPlac)) %>%
    select(
      NumDisp, NumPlac, Cycle, Strate, 
      PoidsPlacette, CorrectionPente, Pente, # Pente : "min-max"
      Gestion
    ) %>%
    # rajout des informations de la table cycles
    full_join(
      Cycles[, c("NumDisp", "NumPlac", "Cycle", "Annee", "Coeff", "DiamLim")], 
      by = c("NumDisp", "NumPlac", "Cycle")
    ) %>%
    # calcul du nombre de placettes
    group_by(
      NumDisp, Cycle, Strate, PoidsPlacette, Annee, Coeff, DiamLim, 
      CorrectionPente, Gestion
    ) %>%
    summarise(NbPlac = length(NumPlac)) %>%
    ungroup() %>%
    group_by(NumDisp, Cycle) %>%
    mutate(
      NbPlacTot = sum(NbPlac), 
      Annee = as.character(Annee)
    ) %>%
    ungroup() %>%
    # ajout de la liste des références de codes écologiques
    full_join(ecocodes_ref_by_disp, by = c("NumDisp", "Cycle", "Strate")) %>%
    # ajout du critère SIG (présence/absence du dispositif dans le shape des placettes)
    left_join(sf, by = "NumDisp") %>% 
    mutate(SIG = ifelse(is.na(SIG), 0, SIG)) %>% 
    # rajout de la liste des dispositfis en mémoire
    full_join(disp_in_data, by = c("NumDisp", "Cycle", "Strate")) %>%
    # rajout du suivi des formations
    full_join(formations, by = c("NumDisp", "Cycle")) %>% 
    # ajout du nom et de la surface des dispositifs
    left_join(Dispositifs[, c("Nom", "NumDisp", "Surface1")], by = "NumDisp") %>%
    # rajout des commentaires du tableau de suivi actuel
    left_join(
      Suivi[, c("NumDisp", "Cycle", "Commentaires")], 
      by = c("NumDisp", "Cycle")
    ) %>%
    distinct() %>%
    rename(
      "H\u00F4te_Formation" = "Hote_Formation", 
      "Ann\u00E9e_Formation" = "Annee_Formation"
    ) %>%
    select(
      Nom, NumDisp, Cycle, Strate, PoidsPlacette, Annee, Coeff, DiamLim, 
      CorrectionPente, Gestion, NbPlac, NbPlacTot, Ref_CodeEcolo, Surface1, 
      SIG, Data_State, Id_Formation, Hôte_Formation, Année_Formation, 
      Formation_Dendro, Commentaires
      ) %>% 
    arrange(NumDisp, Cycle, Strate)
##### /\ #####
  
  
  ##### 2/ Ecriture du classeur de suivi (à valider avant d'intégrer à psdrfListes) #####
  # -- définition des niveaux de style
  # niveau 1
  style_level_1 <- c("Nom", "NumDisp", "Cycle", "Strate")
  # niveau 2
  style_level_2 <- c(
    "PoidsPlacette", "Annee", "Coeff", "DiamLim", 
    "CorrectionPente", "Gestion", "NbPlac", "NbPlacTot", 
    "Ref_CodeEcolo", "Surface1"
  )
  # niveau 3
  style_level_3 <- c(
    "SIG", "Id_Formation", "H\u00F4te_Formation", 
    "Ann\u00E9e_Formation", "Formation_Dendro", 
    "Data_State"
  )
  # niveau 4
  style_level_4 <- c("Commentaires")
  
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
  
  # -- distribution des styles sur l'ensemble de la feuille à éditer
  # TODO ? : rajouter sécurité si on a une end_col > à une start_row (ex: colonne NumDisp positionnée au milieu)
  share_styles_by_sheet <- 
    get_share_styles_by_sheet(share_styles_by_col, suivi_to_edit, var = "NumDisp") %>% 
    mutate(sheets = "EditSuivi")
  
  # -- création du workbbok
  wb <- createWorkbook()
  
  # -- écriture de la feuille 'EditSuivi'
  addWorksheet(wb, "EditSuivi", gridLines = T)
  writeData(wb, "EditSuivi", suivi_to_edit)
  
  # -- mise en forme
  layout_wb(
    wb, styles = styles_list, share_styles_by_sheet,
    style_separate_medium_row, separate_all = T
  )
  
  # -- fusion des cellules
  merge_cells(wb, "EditSuivi", suivi_to_edit, "NumDisp", "NumDisp")
  merge_cells(wb, "EditSuivi", suivi_to_edit, "NumDisp", "Nom")
  merge_cells(wb, "EditSuivi", suivi_to_edit, "NumDisp", "Cycle")
  merge_cells(wb, "EditSuivi", suivi_to_edit, c("NumDisp", "Cycle"), "Strate")
  
  # -- set cell widths and cell heights
  # remove widths and heights
  removeColWidths(wb, sheet = "EditSuivi", cols = 1:dim(suivi_to_edit)[2])
  removeRowHeights(wb, "EditSuivi", rows = 1)
  # new cell widths
  ## title
  setColWidths(wb, sheet = "EditSuivi", cols = 1:(dim(suivi_to_edit)[2]-1), widths = "auto")
  ## general
  setColWidths(wb, sheet = "EditSuivi", cols = dim(suivi_to_edit)[2], widths = 35)
  # new cell widths
  ## title
  setRowHeights(wb, "EditSuivi", rows = 1, heights = 100)
  ## general
  setRowHeights(wb, "EditSuivi", rows = 2:dim(suivi_to_edit)[2], heights = "auto")
  
  # -- sauvegarde du classeur
  saveWorkbook(wb, "data/PSDRF_extract/excel/EditSuivi.xlsx", overwrite = TRUE)
  ##### /\ #####
  

  # -- message de fin
  msg <- tk_messageBox(
    type = "ok", 
    message = "Edition du classeur de suivi termin\u00E9e", 
    caption = "Fin \u00E9dition classeur de suivi", 
    icon = 'info'
  )
}
