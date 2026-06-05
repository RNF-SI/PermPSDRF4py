#' Mise en forme des fichiers d'inventaire au format "Dendro2" ou au format "PermPSDRF.
#' @description Cette fonction permet de faire l'aller-retour entre les formats de classeur d'inventaire utilisés dans le logciel dendro et dans le traitement de données RStudio.
#' @return La fonction retourne un classeur excel au format choisit par le paramètre template.
#'
#' @param repPSDRF = répertoire de travail
#' @param template = choix du modèle de classeur à adopter. 2 valeurs possibles : "Tablette" pour une utilisation du fichier rendu sous le logiciel "Dendro2", ou "PermPSDRF" pour un traitement des données avec le package R "PermPSDRF.
#'
#' @author Valentin DEMETS
#' @importFrom stringr str_split
#' @importFrom stringr str_wrap
#' @importFrom gWidgets2 font<-
#' @importFrom stringr str_detect
#' @importFrom gWidgets2 gcheckboxgroup
#' @importFrom stringr str_wrap
#' @export

psdrf_ModeleTablette <- function(repPSDRF, template="Tablette") {
  NumDisp <- NULL
  NumPlac <- NULL
  NumArbre <- NULL
  Cycle <- NULL
  Essence <- NULL
  Azimut <- NULL
  Dist <- NULL
  Diam1 <- NULL
  Diam2 <- NULL
  Type <- NULL
  Haut <- NULL
  StadeD <- NULL
  StadeE <- NULL
  Taillis <- NULL
  Coupe <- NULL
  Limite <- NULL
  CodeEcolo <- NULL
  Ref_CodeEcolo <- NULL
  Observation <- NULL
  Id <- NULL
  DiamIni <- NULL
  DiamMed <- NULL
  DiamFin <- NULL
  Longueur <- NULL
  Contact <- NULL
  Chablis <- NULL
  SsPlac <- NULL
  Class1 <- NULL
  Class2 <- NULL
  Class3 <- NULL
  Recouv <- NULL
  Abroutis <- NULL
  Transect <- NULL
  Diam <- NULL
  Angle <- NULL
  Repere <- NULL
  Strate <- NULL
  PoidsPlacette <- NULL
  Pente <- NULL
  CorrectionPente <- NULL
  Exposition <- NULL
  Habitat <- NULL
  Station <- NULL
  Typologie <- NULL
  Groupe <- NULL
  Groupe1 <- NULL
  Groupe2 <- NULL
  Ref_Habitat <- NULL
  Precision_Habitat <- NULL
  Ref_Station <- NULL
  Ref_Typologie <- NULL
  Descriptif_Groupe <- NULL
  Descriptif_Groupe1 <- NULL
  Descriptif_Groupe2 <- NULL
  Date_Intervention <- NULL
  Nature_Intervention <- NULL
  Gestion <- NULL
  Coeff <- NULL
  DiamLim <- NULL
  Date <- NULL
  Cheminement <- NULL
  PrecisionGPS <- NULL
  Dispositifs <- NULL
  info <- NULL


  setwd(repPSDRF)
  load("Tables/psdrfCodes.Rdata")
  if (template=="Tablette") {
  ListFile <- tk_choose.files(caption="Choix du/des fichier(s) d'inventaire \u00E0 mettre en forme pour utilisation sur tablette",
                          multi=T,
                          filters=matrix(c(".xlsx",".xlsx"),1,2,byrow=FALSE))
  }
  if (template=="PermPSDRF") {
    ListFile <- tk_choose.files(caption="Choix du/des fichier(s) d'inventaire \u00E0 mettre en forme pour archivage/analyse des donn\u00E9es",
                            multi=T,
                            filters=matrix(c(".xlsx",".xlsx"),1,2,byrow=FALSE))
  }

  # # ---------------- Initialisation
  # Placettes <- data.frame()
  # Arbres    <- data.frame()
  # PCQM    <- data.frame()
  # Reges     <- data.frame()
  # Transect  <- data.frame()
  # BMSsup30  <- data.frame()
  # Reperes   <- data.frame()
  # Cycles    <- data.frame()

  # ---------------- Import
  ErrPlacettes <- c()
  ErrArbres <- c()
  ErrPCQM <- c()
  ErrRege <- c()
  ErrTransect <- c()
  ErrBMSsup30 <- c()
  ErrReperes <- c()
  ErrCycles <- c()
  pb <- tkProgressBar("Progression", "Importation des classeurs d'inventaire (%)",
                      0, 100, width=500)
  for (i in 1:length(ListFile)) {
    file <- ListFile[[i]]
    print(file)

    # Détection du protocole :
    ListSheetNames <- getSheetNames(file)
    # ----- Gestion de la différence au niveau du protocole (BMSsup20 et BMSsup30)
    if (!is.element("BMSsup20", ListSheetNames)) {
      TempPCQM <- data.frame()
      TempArbres            <- read.xlsx(file, sheet="Arbres") %>%
        select(NumDisp, NumPlac, NumArbre, Cycle, # Quart, Population
               Essence, Azimut, Dist,
               Diam1, Diam2, Type, Haut, #Diam
               StadeD, StadeE, Taillis,
               Coupe, Limite, CodeEcolo,
               Ref_CodeEcolo, Observation)
      # select(NumDisp,NumPlac,NumArbre,Cycle,Essence,Azimut,Dist,Diam1,Diam2,Type,Haut,HautV,StadeD,StadeE,Taillis,Coupe,Limite,CodeEcolo,REf_CodeEcolo,Observation)
      if (is.element(TRUE,is.na(TempArbres$NumDisp)) & dim(TempArbres)[1] > 0) {
        ErrArbres <- c(ErrArbres,str_sub(file,1,str_locate(file," ")-1)[1])
      }

      TempBMSsup30          <- read.xlsx(file, sheet="BMSsup30") %>%
        select(NumDisp,NumPlac,Id,NumArbre,Cycle,Essence,Azimut,Dist,
               DiamIni,DiamMed,DiamFin,Longueur,Contact,Chablis,StadeD,StadeE,Observation)
      if (length(TempBMSsup30$NumDisp) > 0) {
        if (is.element(TRUE,is.na(TempBMSsup30$NumDisp)) & dim(TempBMSsup30)[1] > 0) {
          ErrBMSsup30 <- c(ErrBMSsup30,str_sub(file,1,str_locate(file," ")-1)[1])
        }
      } else {
        print(paste0("Attention colonne NumDisp vide dans la feuille BMSsup30 pour le dispositif ",file))
      }
    } else {
      TempArbres <- data.frame()
      TempPCQM             <- read.xlsx(file, sheet="Arbres")
      if (is.element(TRUE,is.na(TempPCQM $NumDisp)) & dim(TempPCQM )[1] > 0) {
        ErrArbres <- c(ErrArbres,str_sub(file,1,str_locate(file," ")-1)[1])
      }
      TempBMSsup30          <- read.xlsx(file, sheet="BMSsup20")
      if (length(TempBMSsup30$NumDisp) > 0) {
        if (is.element(TRUE,is.na(TempBMSsup30$NumDisp)) & dim(TempBMSsup30)[1] > 0) {
          ErrBMSsup30 <- c(ErrBMSsup30,str_sub(file,1,str_locate(file," ")-1)[1])
        }
      } else {
        print(paste0("Attention colonne NumDisp vide dans la feuille BMSsup30 pour le dispositif ",file))
      }
    }


    TempPlacettes         <- read.xlsx(file, sheet="Placettes")
    TempPlacettes <- TempPlacettes[,names(TempPlacettes) %in%
                                     c("NumDisp", "NumPlac", "Cycle", "Strate","PoidsPlacette",
                                       "Pente", "CorrectionPente", "Exposition", "PrecisionGPS",
                                       "Habitat", "Station", "Typologie", "Groupe", "Groupe1", "Groupe2",
                                       "Ref_Habitat", "Precision_Habitat", "Ref_Station", "Ref_Typologie",
                                       "Descriptif_Groupe", "Descriptif_Groupe1", "Descriptif_Groupe2",
                                       "Date_Intervention", "Nature_Intervention", "Gestion", "Cheminement",
                                       "Coeff", "DiamLim", "Date")]
    if (template=="PermPSDRF") {
      if (length(which(!is.na(TempPlacettes$Date))) > 0) {
      TempPlacettes$Annee <- as.Date(TempPlacettes$Date, "%d/%m/%Y")
      TempPlacettes$Annee <- as.numeric(format(TempPlacettes$Annee, "%Y"))
      TempPlacettes <- rename_(TempPlacettes,
                               "Ann\u00E9e"="Annee")
      } else {
        TempPlacettes$Annee <- NA
        TempPlacettes <- rename_(TempPlacettes,
                                 "Ann\u00E9e"="Annee")
      }
    }
    if (is.element(TRUE,is.na(TempPlacettes$NumDisp)) & dim(TempPlacettes)[1] > 0) {
      # ErrPlacettes <- c(ErrPlacettes,str_sub(file,1,str_locate(file," ")-1)[1])
      ErrPlacettes <- c(ErrPlacettes,file)
    }

    TempReges              <- read.xlsx(file, sheet="Rege") %>%
      select(NumDisp,NumPlac,SsPlac,Cycle,Essence,
             Recouv,Class1,Class2,Class3,Taillis,Abroutis,Observation)
    if (length(TempReges$NumDisp) > 0) {
      if (is.element(TRUE,is.na(TempReges$NumDisp)) & dim(TempReges)[1] > 0) {
        ErrRege <- c(ErrRege,str_sub(file,1,str_locate(file," ")-1)[1])
      }
    } else {
      print(paste0("Attention colonne NumDisp vide dans la feuille Rege pour le dispositif ",file))
    }

    TempTransect          <- read.xlsx(file, sheet="Transect") %>%
      select(NumDisp, NumPlac, Id, Cycle,
             Essence, Transect, Dist,
             Diam, Contact, Angle, Chablis,
             StadeD, StadeE, Observation)
    if (is.element(TRUE,is.na(TempTransect$NumDisp)) & dim(TempTransect)[1] > 0) {
      ErrTransect <- c(ErrTransect,str_sub(file,1,str_locate(file," ")-1)[1])
    }

    TempReperes           <- read.xlsx(file, sheet="Reperes") %>%
      select(NumDisp,NumPlac,Azimut,Dist,Diam,Repere,Observation)
    if (suppressWarnings(is.element(TRUE,is.na(TempReperes$NumDisp)) & dim(TempReperes)[1] > 0)) {
      ErrReperes <- c(ErrReperes,str_sub(file,1,str_locate(file," ")-1)[1])
    }

    TempCycles            <- read.xlsx(file, sheet="Cycles")
    if (dim(TempCycles)[1] > 0) {
      if (is.element(TRUE,is.na(TempCycles$NumDisp))) {
        ErrCycles <- c(ErrCycles,str_sub(file,1,str_locate(file," ")-1)[1])
      }
    }
    # if (template=="Tablette") {
    # TempCycles[,"Ann\u00E9e"] <- NULL
    # }

    # TempCycles$Annee <- as.numeric(as.character(TempCycles[,"Ann\u00E9e"]))
    # pos1 <- which(TempCycles$Annee > 3000)
    # if (length(pos1) > 0) {
    #   TempCycles$Annee <- convertToDate(TempCycles$Annee)
    #   TempCycles$Annee <- format(TempCycles$Annee, "%Y")
    #   pos <- which(TempCycles$Annee < 2000)
    #   if (length(pos) > 0) {
    #     print(paste0("Attention valeurs d'ann\u00E9e fausses dans la feuille Cycles pour le dispositif ",
    #                  file,
    #                  ". Correction auto :Ann\u00E9e r\u00E9cup\u00E9r\u00E9e depuis date"))
    #     TempCycles$Annee <- format(TempCycles$Date, "%Y")
    #     TempCycles$Annee <- as.numeric(TempCycles$Annee)
    #   }
    # }
    # TempCycles$Date <- format(TempCycles$Date, "%d/%m/%Y")

    # ----- Gestion des feuilles Placettes et Cycles.
    if (template=="Tablette") {
      TempPlacettes <- left_join(TempPlacettes,TempCycles) %>%
        select(NumDisp,NumPlac,Cycle,Strate,PoidsPlacette,Pente,CorrectionPente,
               Exposition,Habitat,Station,Typologie,Groupe,Groupe1,Groupe2,
               Ref_Habitat,Precision_Habitat,Ref_Station,Ref_Typologie,
               Descriptif_Groupe,Descriptif_Groupe1,Descriptif_Groupe2,
               Date_Intervention,Nature_Intervention,Gestion,Coeff,DiamLim,Date,Cheminement)
    }
    if (template=="PermPSDRF") {
      if (dim(TempCycles)[1] > 0) {
      TempCycles <- left_join(TempCycles,TempPlacettes[,c(names(TempCycles))]) %>%
        distinct()
      } else {
        TempCycles <- TempPlacettes[,c(names(TempCycles),"Ann\u00E9e")]
      }
      TempPlacettes <- mutate(TempPlacettes,
                              PrecisionGPS=NA) %>%
        select(NumDisp,NumPlac,Cycle,Strate,PoidsPlacette,Pente,CorrectionPente,
               Exposition,Habitat,Station,Typologie,Groupe,Groupe1,
               Groupe2,Ref_Habitat,Precision_Habitat,Ref_Station,Ref_Typologie,
               Descriptif_Groupe,Descriptif_Groupe1,Descriptif_Groupe2,
               Date_Intervention,Nature_Intervention,Gestion,PrecisionGPS,Cheminement)
    }

    # -------
  #   Placettes <- rbind(Placettes,TempPlacettes)
  #   Arbres    <- rbind(Arbres,TempArbres)
  #   PCQM     <- rbind(PCQM ,TempPCQM )
  #   Reges     <- rbind(Reges,TempReges)
  #   Transect  <- rbind(Transect,TempTransect)
  #   BMSsup30  <- rbind(BMSsup30,TempBMSsup30)
  #   Reperes   <- rbind(Reperes,TempReperes)
  #   Cycles    <- rbind(Cycles,TempCycles)
  #   info <- round(i/length(ListFile)*100)
  #   setTkProgressBar(pb, info, paste0("Importation des classeurs d'inventaire en cours : (",info," %)"),
  #                    paste0(info,"% done"))
  # }
  Err <- c() # attention : il est important qu'aucun vide dans les NumDisp ne passe car les Verif se font par rapport à NumDisp. Impossible de localiser le vide(quel dispositif ?) ailleurs qu'à cette étape
  for (var in c("ErrPlacettes","ErrArbres","ErrRege","ErrTransect",
                "ErrBMSsup30","ErrReperes","ErrCycles")) {
    if (length(get(var)) > 0) {
      assign(var,paste0("Num\u00E9ro de dispositif vide d\u00E9tect\u00E9 dans la feuille ",
                        str_sub(var,4,-1),
                        " du dispositif ",
                        paste0(get(var),collapse=","),
                        ". A compl\u00E9ter"))

      Err <- ifelse(length(Err) > 0,paste(Err,get(var),sep="\n"),get(var))
    }
  }
  if (length(Err) > 0) {
    warning(Err)
  }































  # Construction des styles des différentes feuilles du classeur d'inventaire
  # Title <- createStyle(fontName="Times New Roman", fontSize=12, fontColour="dodgerblue4", border= "Bottom",
  #                      fgFill="tan1", textDecoration="bold", wrapText=F,valign="top",halign="center",
  #                      textRotation=90) #
  Style1 <- createStyle(fontColour="dodgerblue4", border= "Bottom",
                        fgFill="tan1", textDecoration="bold", wrapText=F,valign="top",halign="center",
                        textRotation=90) #
  Style2 <- createStyle(border= "Bottom",
                        fgFill="mediumaquamarine", textDecoration="bold", wrapText=F,valign="top",halign="center",
                        textRotation=90) #
  Style3 <- createStyle(border= "RightBottom",
                        fgFill="darkslategray1", textDecoration="bold", wrapText=F,valign="center",halign="center") #
  StyleGeneral1 <- createStyle(border= "LeftRight",
                               # fgFill="darkslategray1", textDecoration="bold",
                               wrapText=T,
                               valign="center", halign="center")

  # Ecriture des classeurs d'inventaire
  # DirSave <- getwd()
  wb <- createWorkbook()
  modifyBaseFont(wb, fontSize=10, fontName="Arial Unicode MS")

  Tabs <- list(TempPlacettes,TempCycles,TempArbres,TempReges,TempTransect,TempBMSsup30,TempReperes)


    ListSheet <- c("Placettes","Cycles","Arbres","Rege","Transect","BMSsup30","Reperes") # changement2 : ordre

  #   if (is.element(disp,unique(Dispositifs$NumDisp))) {
  NameDisp <- Dispositifs$Nom[match(unique(TempCycles$NumDisp),Dispositifs$NumDisp)]
  NameDisp <- paste0(unique(TempCycles$NumDisp),"-",NameDisp)
  NameDisp <- gsub(" ", "", NameDisp, fixed = T)
  NameDisp <- gsub("'", "", NameDisp, fixed = T)
  NameDisp <- gsub("\u00EA", "e", NameDisp, fixed = T)
  NameDisp <- gsub("\u00E2", "a", NameDisp, fixed = T)
  NameDisp <- gsub("\u00E9", "e", NameDisp, fixed = T)
  NameDisp <- gsub("\u00E8", "e", NameDisp, fixed = T)
  NameDisp <- gsub("\u00FB", "u", NameDisp, fixed = T)
  NameDisp <- gsub("\u00EE", "i", NameDisp, fixed = T)
  NameDisp <- gsub("\u00F4", "o", NameDisp, fixed = T)
  #   }
  for (k in 1:length(Tabs)) {
    # sheet=Tabs[[1]]
    # temp <- get(sheet)
    temp <- Tabs[[k]]
    sheet <- ListSheet[k]
    temp <- temp[,c(which(colnames(temp) %in% c("NumDisp","NumPlac","Cycle","NumArbre","Id","SsPlac")),
                    which(!colnames(temp) %in% c("NumDisp","NumPlac","Cycle","NumArbre","Id","SsPlac",
                                                 "Coupe","Limite","Limite2","CodeEcolo",
                                                 "Ref_CodeEcolo","Observation")),
                    which(colnames(temp) %in% c("Coupe","Limite","Limite2","CodeEcolo",
                                                "Ref_CodeEcolo","Observation")))] # Rangement <-> Styles
    # ColsTitle <- which(colnames(temp) %in% c("NumDisp","NumPlac","Cycle","NumArbre","Id","SsPlac"))
    ColsTitle1 <- factor(colnames(temp), levels=c("NumDisp","NumPlac","Id","NumArbre",
                                                  "SsPlac","Cycle"))
    ColsTitle1 <- sort(ColsTitle1)
    ColsTitle1 <- as.character(ColsTitle1)
    posTitle1 <- 1:length(ColsTitle1)

    ColsTitle2 <- factor(colnames(temp),
                         levels=c("Essence","Azimut","Transect","Dist","Orientation",
                                  "Diam","Diam1","Diam2","DiamIni","DiamMed","DiamFin",
                                  "Longueur",
                                  "Contact","Angle","Chablis","Type","Haut","HautV",
                                  "StadeD","StadeE","Liane","DiamLiane",
                                  "Recouv","Class1","Class2","Class3","Total",
                                  "Taillis","Coupe","Limite","CodeEcolo","Ref_CodeEcolo",
                                  "Abroutis","Repere",

                                  "Strate","PoidsPlacette","Pente","CorrectionPente",
                                  "Exposition","PrecisionGPS",
                                  "Castor","Frottis","Boutis",
                                  "ProfApp","ProfHydr","Texture",
                                  "Habitat","Station","Typologie",
                                  "Groupe","Groupe1","Groupe2",
                                  "Ref_Habitat","Precision_Habitat","Ref_Station","Ref_Typologie",
                                  "Descriptif_Groupe",
                                  "Descriptif_Groupe1","Descriptif_Groupe2",
                                  "Date_Intervention","Nature_Intervention","Gestion",
                                  "Coeff","DiamLim","Date","Ann\u00E9e"))
    ColsTitle2 <- sort(ColsTitle2)
    ColsTitle2 <- as.character(ColsTitle2)
    posTitle2 <- max(posTitle1,na.rm=T)+1:length(ColsTitle2)

    ColsTitle3 <- factor(colnames(temp), levels=c("Observation","Cheminement"))
    ColsTitle3 <- sort(ColsTitle3)
    ColsTitle3 <- as.character(ColsTitle3)
    if (length(ColsTitle3) > 0) {
      posTitle3 <- max(posTitle2,na.rm=T)+1:length(ColsTitle3)
    } else {posTitle3 <- NULL}
    # Réécriture du classeur
    addWorksheet(wb, sheet, gridLines=T)
    writeData(wb, sheet, temp)

    addStyle(wb, sheet, Style1, rows=rep(1,length(ColsTitle1)), cols=posTitle1)

    addStyle(wb, sheet, Style2, rows=rep(1,length(ColsTitle2)), cols=posTitle2)

    addStyle(wb, sheet, Style3, rows=rep(1,length(ColsTitle3)), cols=posTitle3)
    if (dim(temp)[1] > 0) {
    addStyle(wb, sheet, StyleGeneral1, rows=2:(dim(temp)[1]+1), cols=1:dim(temp)[2], gridExpand=T)
    }


    removeColWidths(wb, sheet = sheet, cols = 1:dim(temp)[2])
    removeRowHeights(wb, sheet, rows=1)
    setColWidths(wb, sheet = sheet, cols = 1:dim(temp)[2], widths = "auto")
    setRowHeights(wb, sheet, rows=1, heights=100)
  }
  dir.create("Out", showWarnings = F)
  dir.create(paste0("Out/",NameDisp), showWarnings = F)
  dir.create(paste0("Out/",NameDisp,"/ModeleSaisie"), showWarnings = F)
  if (template=="Tablette") {
  dir.create(paste0("Out/",NameDisp,"/ModeleSaisie/Tablette"), showWarnings = F)
  saveWorkbook(wb,
               paste0("Out/",NameDisp,"/ModeleSaisie/Tablette/ModeleTablette_",NameDisp,".xlsx"),
               overwrite = TRUE)
  DirSave <- paste0("Out/ModeleSaisie/",NameDisp,"/Tablette")
  }
  if (template=="PermPSDRF") {
  dir.create(paste0("Out/",NameDisp,"/ModeleSaisie/PermPSDRF"), showWarnings = F)
  saveWorkbook(wb,
               paste0("Out/",NameDisp,"/ModeleSaisie/PermPSDRF/ModeleTraitement_",NameDisp,".xlsx"),
               overwrite = TRUE)
  DirSave <- paste0("Out/ModeleSaisie/",NameDisp,"/PermPSDRF")
  }
  print(paste0("Nouveau classeur \u00E9crit pour le dispositif ",NameDisp," \u00E0 l'emplacement suivant : ",DirSave))
  info <- round(match(file,ListFile)/length(ListFile)*100)
  tk_messageBox(type="ok",
                message=paste0("Nouveau classeur \u00E9crit pour le dispositif ",
                               NameDisp," \u00E0 l'emplacement suivant : ",DirSave))
  setTkProgressBar(pb, info, paste0("Importation des classeurs d'inventaire en cours : (",info," %)"),
                                      paste0(info,"% done"))
  }
}
