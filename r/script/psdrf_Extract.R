#' Extraction des fichiers de la base PSDRF
#' @description Fonction générant une interface permettant de filtrer les données de la base PSDRF
#' selon un ou plusieurs critères. Les données extraites sont ensuite écrites dans une archive '.Rdata'.
#'
#' @return La fonction renvoie une archive '.Rdata' contenant les données filtrées.
#'
#' @param repPSDRF = répertoire de travail
#'
#' @author Demets Valentin
#' @importFrom gWidgets2 gcombobox
#' @importFrom gWidgets2 gradio
#' @importFrom gWidgets2 gbutton
#' @importFrom gWidgets2 svalue
#' @importFrom gWidgets2 visible<-
#' @importFrom gWidgets2 svalue<-
#' @importFrom gWidgets2 glayout
#' @importFrom gWidgets2 gcombobox
#' @importFrom gWidgets2 gbutton
#' @importFrom gWidgets2 gwindow
#' @importFrom gWidgets2 ggroup
#' @importFrom gWidgets2 glabel
#' @importFrom gWidgets2 gbutton
#' @importFrom stringr str_extract
#' @importFrom stringr str_sub
#' @importFrom stringr str_locate
#' @importFrom dplyr left_join
#' @importFrom dplyr %>%
#' @importFrom dplyr mutate
#' @importFrom dplyr right_join
#' @export

psdrf_Extract <- function(repPSDRF) {
  Placettes <- NULL
  NumPlac <- NULL
  CodeDurete <- NULL
  CodeEcologie <- NULL
  CodeEcorce <- NULL
  CodeEssence <- NULL
  CodeTypoArbres <- NULL

  # ----- Chargement des données
# repPSDRF <- "/Users/Valentin/Foret/Travail/Programmation/PSDRF"
  setwd(repPSDRF)
  load("Tables/psdrfCodes.Rdata")
  load("Tables/psdrfDonneesBrutes.Rdata")
  load("Tables/psdrfTablesBrutes.RData")

  # ----- Filtre personnalisé
  # Définition possibilités de choix
  tFilter_choices <- data.frame(items=c("Aucun",
                                        "Non vides",
                                        "est inf\u00E9rieur strictement \u00E0 ",
                                        "est inf\u00E9rieur ou \u00E9gal \u00E0 ",
                                        "est \u00E9gal \u00E0 ",
                                        "est sup\u00E9rieur ou \u00E9gal \u00E0 ",
                                        "est sup\u00E9rieur strictement \u00E0 ",
                                        "est diff\u00E9rent de ",
                                        "est \u00E9l\u00E9ment de ",

                                        "Aucun",
                                        "Non vides",
                                        "contient ",
                                        "ne contient pas "),
                                classes=c(rep("numeric",9),
                                          rep("character",4)),
                                math=c("Aucun","test","<", "<=", "==", ">=", ">", "!=", "is.element",

                                       "Aucun","test", "", "!"),
                                stringsAsFactors=F)
  # Tables correspondance pour traitement des choix effectués
  Corresp_TabWidget <- data.frame(Widget=c("gNumDisp", "gCycle", "gStrate", "gPoidsPlacette",
                                           "gPente", "gExposition", "gHabitat", "gStation",
                                           "gTypologie", "gGroupe", "gGroupe1", "gGroupe2",
                                           "gDate_Intervention", "gGestion"),
                                  Champ=c("NumDisp", "Cycle", "Strate", "PoidsPlacette",
                                          "Pente", "Exposition", "Habitat", "Station",
                                          "Typologie", "Groupe", "Groupe1", "Groupe2",
                                          "Date_Intervention", "Gestion"),
                                  Tab=rep("Placettes",14),
                                  stringsAsFactors=F)

  # ---------- Fonction widget filtre personnalisé ---------- #
  Filter_perso <- function(champ, champ2, Default1, Default2) {
    # Fenêtre d'interface
    wFilter_perso <- gwindow(paste0("Filtre personnalis\u00E9 - Champ : ",
                                    champ),
                             visible=TRUE, width=450, height=200)
    lFilter_perso <- glayout(container=wFilter_perso)
    # Bouton filtre argument 1 haut-gauche (1)
    if (is.numeric(Placettes[,champ])) {
      items <- tFilter_choices$items[tFilter_choices$classes=="numeric"]

    } else {
      items <- tFilter_choices$items[tFilter_choices$classes=="character"]
    }

    bFilter_arg1 <- gcombobox(items=items,
                              container=lFilter_perso)
    # Bouton filtre liste valeurs 1 haut-droite (1)
    bFilter_list1 <- gcombobox(items=sort(unique(Placettes[,champ])),
                               editable=T,
                               container=lFilter_perso)

    # Bouton ET/OU
    bCombine <- gradio(c("et","ou"), horizontal=T, container=lFilter_perso)

    # Bouton filtre argument 2 haut-gauche (2)
    bFilter_arg2 <- gcombobox(items=items, container=lFilter_perso)
    # Bouton filtre liste valeurs 2 haut-droite (2)
    bFilter_list2 <- gcombobox(items=sort(unique(Placettes[,champ])),
                               editable=T,
                               container=lFilter_perso)
    # Bouton confirmer choix => valeur transmise à 1ère fenêtre
    bValide <- gbutton("Ok", container=lFilter_perso,
                       handler=function(h) {
                         # ListWidgets_perso <<- list(c(svalue(lFilter_perso[1,1]),
                         #                                          svalue(lFilter_perso[1,2]),
                         #                                          svalue(lFilter_perso[2,1]),
                         #                                          svalue(lFilter_perso[3,2]),
                         #                                          svalue(lFilter_perso[3,2])))
                         #              assign("Answer", 1,
                         #                     envir=globalenv())
                         Answer <- data.frame(Arg=c(svalue(bFilter_arg1), svalue(bFilter_arg2)),
                                              List=c(svalue(bFilter_list1), svalue(bFilter_list2)),
                                              stringsAsfactors=F)
                         pos <- which(Answer$Arg != "Aucun")
                         if (length(pos) == 0) {
                           Text_Answer <- "Aucun"
                         }
                         if (length(pos) == 1) {
                           pos_nonvide <- which(Answer$Arg == "Non vides")
                           if (length(pos_nonvide) > 0) {
                             Answer$List[pos_nonvide] <- ""
                           }
                           Text_Answer <- paste0(Answer$Arg[pos],
                                                 Answer$List[pos])
                         }
                         if (length(pos) == 2) {
                           pos_nonvide <- which(Answer$Arg == "Non vides")
                           if (length(pos_nonvide) > 0) {
                             Answer$List[pos_nonvide] <- ""
                           }
                           Text_Answer <- paste0(Answer$Arg,
                                                 Answer$List,
                                                 collapse=paste0(" ",
                                                                 # ifelse(svalue(bCombine)=="et",
                                                                 #        "AND",
                                                                 #        "OR"),
                                                                 svalue(bCombine),
                                                                 " "))
                         }
                         svalue(champ2)  <- Text_Answer #$FiltreAuto
                         # Answer <- 1

                         # Nouvelles valeurs par défaut :
                         # Default$Default_arg1 <- svalue(bFilter_arg1)
                         # Default$Default_list1 <- svalue(bFilter_list1)
                         # Default$Default_arg2 <- svalue(bFilter_arg2)
                         # Default$Default_list2 <- svalue(bFilter_list2)
                         Default1$items <- c(svalue(bFilter_arg1),
                                             svalue(bFilter_list1),
                                             svalue(bCombine))
                         Default2$items <- c(svalue(bFilter_arg2),
                                             svalue(bFilter_list2))
                         visible(wFilter_perso) <- FALSE
                       })
    # Bouton annuler choix => valeur non transmise à 1ère fenêtre
    bAnnule <- gbutton("Annuler", container=lFilter_perso,
                       handler=function(h) {
                         # assign("Answer", 0,
                         #        envir=globalenv())
                         # Answer <- 0
                         visible(wFilter_perso) <- FALSE
                       })
    # Sauvegarder la réponse oui ou non dans un widget invisible ? Ensuite renseigner la valeur dans
    # la 1ere fenetre

    # Attribution des valeurs par défaut :
    # svalue(bFilter_arg1) <- Default$Default_arg1
    # svalue(bFilter_list1) <- Default$Default_list1
    # svalue(bFilter_arg2) <- Default$Default_arg2
    # svalue(bFilter_list2) <- Default$Default_list2
    svalue(bFilter_arg1)  <- Default1$items[1]
    svalue(bFilter_list1) <- Default1$items[2]
    svalue(bCombine)      <- Default1$items[3]
    svalue(bFilter_arg2)  <- Default2$items[1]
    svalue(bFilter_list2) <- Default2$items[2]

    lFilter_perso[1,1] <- bFilter_arg1
    lFilter_perso[1,2] <- bFilter_list1
    lFilter_perso[2,1] <- bCombine
    lFilter_perso[3,1] <- bFilter_arg2
    lFilter_perso[3,2] <- bFilter_list2
    lFilter_perso[4,1] <- bValide
    lFilter_perso[4,2] <- bAnnule
    # list(bFilter_arg1 = bFilter_arg1,
    #      bFilter_list1 = bFilter_list1,
    #      bCombine = bCombine,
    #      bFilter_arg2 = bFilter_arg2,
    #      bFilter_list2 = bFilter_list2,
    #      bValide = bValide,
    #      bAnnule = bAnnule)
  }

  # ---------- Fonction choix pour les différents champs ---------- #
  Choix <- function(Group, Champ, Champ2) {
    Layout <- glayout(container = Group)#, spacing=20
    # Bouton filtre automatique
    FiltreAuto <-  gcombobox(items=c("Aucun", "Non vides", sort(unique(Placettes[,Champ]))),
                             selected=1,
                             editable=T,
                             container=Layout)
    # Widgets invisibles qui contiennent les valeurs par défaut de la fenêtre "filtre personnalisé".
    # permet de retrouver les valeurs sélectionnées lorsqu'on va et vient entre les 2 fenêtres
    # de l'interface
    Default1 <- gcombobox(items=c("Aucun",
                                  unique(Placettes[,Champ])[1],
                                  "et"),
                          container=Layout)
    Default2 <- gcombobox(items=c("Aucun",
                                  unique(Placettes[,Champ])[1]),
                          container=Layout)
    # Bouton filtre personnalisé
    FiltrePerso <- gbutton("Filtre personnalis\u00E9", container=Layout,
                           handler=function(h, ...) {
                             Filter_perso(Champ, Champ2, Default1, Default2)
                             # ListWidgets2 <<- ListWidgets_perso
                             # answer <- Answer
                             # if (answer==1) {
                             # svalue(Layout[1,2]) <- paste0(unlist(ListWidgets2),
                             #                               collapse=" ")
                             # }
                           })
    # Position des widgets
    # Layout[1,1] <- Champ
    Layout[1,2] <- FiltreAuto
    Layout[1,3] <- FiltrePerso
    # Valeurs à retourner
    FiltreAuto
    # list(FiltreAuto = FiltreAuto, FiltrePerso = FiltrePerso)
  }

  # ----- Fenêtre d'interface ---------- #
  wFilter <- gwindow("Filtrage des donn\u00E9es PSDRF - choix des param\u00E8tres :",
                     visible=FALSE, width=700, height=500)
  # -- groupe principal
  gFilter <- ggroup(container=wFilter, horizontal=F, spacing=5, use.scrollwindow = TRUE)

  # 1er sous-groupe : champs de la table 'Placettes'
  glabel("Champs de la table 'Placettes'", container=gFilter)
  lFilter <- glayout(container=gFilter, spacing=5)

  # -- NumDisp
  lFilter[1,1] <- "NumDisp"
  Group_NumDisp <- ggroup(container=lFilter, horizontal=T)
  gNumDisp <- Choix(Group_NumDisp, "NumDisp", gNumDisp)
  lFilter[1,2] <- Group_NumDisp

  # -- Cycle
  lFilter[2,1] <- "Cycle"
  Group_Cycle <- ggroup(container=lFilter, horizontal=T)
  gCycle <- Choix(Group_Cycle, "Cycle", gCycle)
  lFilter[2,2] <- Group_Cycle

  # -- Strate
  lFilter[3,1] <- "Strate"
  Group_Strate <- ggroup(container=lFilter, horizontal=T)
  gStrate <- Choix(Group_Strate, "Strate", gStrate)
  lFilter[3,2] <- Group_Strate

  # -- PoidsPlacette
  lFilter[4,1] <- "PoidsPlacette"
  Group_PoidsPlacette <- ggroup(container=lFilter, horizontal=T)
  gPoidsPlacette <- Choix(Group_PoidsPlacette, "PoidsPlacette", gPoidsPlacette)
  lFilter[4,2] <- Group_PoidsPlacette

  # -- Pente
  lFilter[5,1] <- "Pente"
  Group_Pente <- ggroup(container=lFilter, horizontal=T)
  gPente <- Choix(Group_Pente, "Pente", gPente)
  lFilter[5,2] <- Group_Pente

  # -- Exposition
  lFilter[6,1] <- "Exposition"
  Group_Exposition <- ggroup(container=lFilter, horizontal=T)
  gExposition <- Choix(Group_Exposition, "Exposition", gExposition)
  lFilter[6,2] <- Group_Exposition

  # -- Habitat
  lFilter[7,1] <- "Habitat"
  Group_Habitat <- ggroup(container=lFilter, horizontal=T)
  gHabitat <- Choix(Group_Habitat, "Habitat", gHabitat)
  lFilter[7,2] <- Group_Habitat

  # -- Station
  lFilter[8,1] <- "Station"
  Group_Station <- ggroup(container=lFilter, horizontal=T)
  gStation <- Choix(Group_Station, "Station", gStation)
  lFilter[8,2] <- Group_Station

  # -- Typologie
  lFilter[9,1] <- "Typologie"
  Group_Typologie <- ggroup(container=lFilter, horizontal=T)
  gTypologie <- Choix(Group_Typologie, "Typologie", gTypologie)
  lFilter[9,2] <- Group_Typologie

  # -- Groupe
  lFilter[10,1] <- "Groupe"
  Group_Groupe <- ggroup(container=lFilter, horizontal=T)
  gGroupe <- Choix(Group_Groupe, "Groupe", gGroupe)
  lFilter[10,2] <- Group_Groupe

  # -- Groupe1
  lFilter[11,1] <- "Groupe1"
  Group_Groupe1 <- ggroup(container=lFilter, horizontal=T)
  gGroupe1 <- Choix(Group_Groupe1, "Groupe1", gGroupe1)
  lFilter[11,2] <- Group_Groupe1

  # -- Groupe2
  lFilter[12,1] <- "Groupe2"
  Group_Groupe2 <- ggroup(container=lFilter, horizontal=T)
  gGroupe2 <- Choix(Group_Groupe2, "Groupe2", gGroupe2)
  lFilter[12,2] <- Group_Groupe2

  # -- Date_Intervention
  lFilter[13,1] <- "Date_Intervention"
  Group_Date_Intervention <- ggroup(container=lFilter, horizontal=T)
  gDate_Intervention <- Choix(Group_Date_Intervention, "Date_Intervention", gDate_Intervention)
  lFilter[13,2] <- Group_Date_Intervention

  # -- Gestion
  lFilter[14,1] <- "Gestion"
  Group_Gestion <- ggroup(container=lFilter, horizontal=T)
  gGestion <- Choix(Group_Gestion, "Gestion", gGestion)
  lFilter[14,2] <- Group_Gestion

  # ----- Bouton Ok ----- #
  gbutton("Ok", container=gFilter, handler=function(h) {
    visible(wFilter) <- FALSE
    # a <- list(gNumDisp=gNumDisp, gCycle=gCycle, gStrate=gStrate, gPoidsPlacette=gPoidsPlacette,
    #           gPente=gPente, gExposition=gExposition, gHabitat=gHabitat, gStation=gStation,
    #           gTypologie=gTypologie, gGroupe=gGroupe, gGroupe1=gGroupe1, gGroupe2=gGroupe2,
    #           gDate_Intervention=gDate_Intervention, gGestion=gGestion)
    # List <- a

    # Tri <- function(List) {
    # Corresp_TabWidget <- data.frame(Widget=c("gNumDisp", "gCycle", "gStrate", "gPoidsPlacette",
    #                                          "gPente", "gExposition", "gHabitat", "gStation",
    #                                          "gTypologie", "gGroupe", "gGroupe1", "gGroupe2",
    #                                          "gDate_Intervention", "gGestion"),
    #                                 Champ=c("NumDisp", "Cycle", "Strate", "PoidsPlacette",
    #                                         "Pente", "Exposition", "Habitat", "Station",
    #                                         "Typologie", "Groupe", "Groupe1", "Groupe2",
    #                                         "Date_Intervention", "Gestion"),
    #                                 Tab=rep("Placettes",14),
    #                                 stringsAsFactors=F)

    # Ensemble des tables concernées par les filtres
    ListTab <- unique(Corresp_TabWidget$Tab)

    TabTri <- c()
    for (j in 1:length(ListTab)) {
      tab <- ListTab[j] # table concernée
      ListWidget <- Corresp_TabWidget$Widget[Corresp_TabWidget$Tab==tab] # widgets touchant
      # cette table
      ListChamp <- Corresp_TabWidget$Champ[Corresp_TabWidget$Tab==tab]
      tab <- get(tab)
      for (i in 1:length(ListWidget)) {
        print(i)
        # i=1
        # i=7
        value <- svalue(get(ListWidget[[i]]))
        champ <- ListChamp[i]
        # test : y a-t-il un filtre paramétré ?
        if (value!="Aucun") {
          # test : le filtre fait-il partie des valeurs de l'attribut filtré ?
          if (is.element(value, tab[,champ])) {
            pos <- which(tab[,champ] == value)
            tab <- tab[pos,]
          } else {
            # Cas où on a un filtre perso

            # arg contient les conditions du filtre personnalisé (2 max)
            arg <- unlist(str_extract_all(value, tFilter_choices$items))
            arg <- arg[!is.na(arg)]
            # remet les arguments dans l'ordre :
            arg <- arg[c(which(as.data.frame(str_locate_all(value, arg))[,1]==1),
                         which(as.data.frame(str_locate_all(value, arg))[,1]!=1))]
            # test : y-a-t-il 1 ou 2 filtres ?
            if (length(arg) == 2) {
              # Valeurs retrouvées
              val1 <- str_sub(value,
                              as.data.frame(str_locate_all(value, arg[1]))[1,2]+1,
                              as.data.frame(str_locate_all(value, arg[2]))[2,1]-5)
              conjonction <- str_sub(value,
                                     as.data.frame(str_locate_all(value, arg[1]))[2,1]-4,
                                     as.data.frame(str_locate_all(value, arg[2]))[2,1]-1)
              conjonction <- ifelse(conjonction==" et ",
                                    " & ", " | ")
              val2 <- str_sub(value,
                              as.data.frame(str_locate_all(value, arg[2]))[2,2]+1,
                              -1)
              if (is.numeric(tab[,champ])) {
                # Sélection à partir de l'expression reconstituée du filtre
                pos <- which(arg == "est \u00E9l\u00E9ment de ")
                if (length(pos) > 0) {
                  if (pos == 1) {
                    subset_txt <- paste0(tFilter_choices$math[match(arg[1],
                                                                     tFilter_choices$items)],
                                          "(",champ,",c(",
                                          val1,"))",

                                          conjonction,

                                          champ," ",
                                          tFilter_choices$math[match(arg[2],
                                                                     tFilter_choices$items)],
                                          " ",val2)
                  }
                  if (pos == 2) {
                    subset_txt <- paste0(champ," ",
                                          tFilter_choices$math[match(arg[1],
                                                                     tFilter_choices$items)],
                                          " ",val1,

                                          conjonction,

                                          tFilter_choices$math[match(arg[pos],
                                                                     tFilter_choices$items)],
                                          "(",champ,",c(",
                                          val2,"))")
                  }
                  if (length(pos) == 2) {
                    subset_txt <- paste0(tFilter_choices$math[match(arg[1],
                                                                     tFilter_choices$items)],
                                          "(",champ,",c(",
                                          val1,")) ",

                                         conjonction,

                                         " ",tFilter_choices$math[match(arg[2],
                                                                        tFilter_choices$items)],
                                         "(",champ,",c(",
                                         val2,"))")
                  }
                } else {
                  subset_txt <- paste0(champ," ",
                                     tFilter_choices$math[match(arg[1],
                                                                tFilter_choices$items)],
                                     " ",val1,

                                     conjonction,

                                     champ," ",
                                     tFilter_choices$math[match(arg[2],
                                                                tFilter_choices$items)],
                                     " ",val2)
                  }
              } else {
                subset_txt <- paste0(tFilter_choices$math[match(arg[1],
                                                                tFilter_choices$items)],
                                     "str_detect(",champ,", '",
                                     val1,"')",

                                     conjonction,

                                     tFilter_choices$math[match(arg[2],
                                                                tFilter_choices$items)],
                                     "str_detect(",champ,", '",
                                     val2,"')")
              }
              # Application du filtre sur tab
              tab <- subset(tab, eval(parse(text=subset_txt)))
            }
            if (length(arg) == 1) {
              if (arg=="Non vides") {
                subset_txt <- paste0("!is.na(",champ,")")
              } else {
              # Valeur retrouvée
              val1 <- str_sub(value,
                              str_locate(value, arg[1])[,2]+1,
                              -1)

              # Sélection à partir de l'expression reconstituée du filtre
              if (arg=="est \u00E9l\u00E9ment de ") {
                subset_txt <- paste0(tFilter_choices$math[match(arg[1],
                                                                tFilter_choices$items)],
                                     "(",champ,",c(",
                                     val1,"))")
              } else {
              subset_txt <- paste0(champ," ",
                                   tFilter_choices$math[match(arg[1],
                                                              tFilter_choices$items)],
                                   val1)
              }
              }
              tab <- subset(tab, eval(parse(text=subset_txt)))
            }
            if (length(arg) == 0) {
              pos <- which(tab[,champ] == value)
              tab <- tab[pos,]
            }
          }
        }# condition value!="Aucun"

      }# boucle for
# if (dim(tab)[1] == 0) {
#   tk_messageBox(type="ok",
#                 message="Attention, l'ensemble sélectionné est nul",
#                 caption="Avertissement",
#                 icon="warning")
# }
      # NumDisp, NumPlac et Cycle triés et contenus dans TabTri
      TabTri <- rbind(TabTri,tab[,c("NumDisp","NumPlac","Cycle")]) %>%
        mutate(NumPlac=as.character(NumPlac))
    }

    # Sécurité si erreur :
    if (dim(TabTri)[1] == 0) {
      tk_messageBox(type="ok",
                    message="Attention : Les filtres choisis conduisent \u00E0 un ensemble nul",
                    icon="warning")
    }

    # ----- A partir de TabTri, constitution d'une archive respectant les filtres
    Arbres <- left_join(TabTri, Arbres)
    BMP <- left_join(TabTri, BMP)
    BMSline <- mutate(BMSline, NumPlac=as.character(NumPlac)) %>%
      right_join(TabTri)
    BMSsup30 <- mutate(BMSsup30, NumPlac=as.character(NumPlac)) %>%
      right_join(TabTri)
    Reges <- mutate(Reges, NumPlac=as.character(NumPlac)) %>%
      right_join(TabTri)
    Taillis <- left_join(TabTri, Taillis)
    # CodeDurete <- left_join(TabTri, CodeDurete)
    # CodeEcologie <- left_join(TabTri, CodeEcologie)
    # CodeEcorce <- left_join(TabTri, CodeEcorce)
    # CodeEssence <- left_join(TabTri, CodeEssence)
    # CodeTypoArbres <- left_join(TabTri, CodeTypoArbres)
    Cat <- left_join(TabTri, Cat)
    Communes <- left_join(TabTri, Communes)
    Dispositifs <- left_join(TabTri, Dispositifs)
    Tarifs <- left_join(TabTri, Tarifs)
    Placettes <- left_join(TabTri, Placettes)

    # ----- Sauvegardes des extractions
    save(Arbres, BMP, BMSline, BMSsup30, Reges, Taillis,
         CodeDurete, CodeEcologie, CodeEcorce, CodeEssence, CodeTypoArbres, Cat,
         Communes, Dispositifs, Tarifs, Placettes,
         file="Tables/Extraction_Base.Rdata")
    # gmessage("Extraction des donn\u00E9es de la base PSDRF termin\u00E9e. Nouvelle archive Extraction_Base.Rdata cr\u00E9\u00E9e",
    #          icon="info")
    tk_messageBox(type="ok",
                  message="Extraction des donn\u00E9es de la base PSDRF termin\u00E9e. Nouvelle archive Extraction_Base.Rdata cr\u00E9\u00E9e",
                  caption="Extraction des donn\u00E9es termin\u00E9e",
                  icon='info')
  })

  # Fenêtre d'interface rendue visible
  visible(wFilter) <- TRUE
}
