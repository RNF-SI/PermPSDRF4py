#' Export des tables elaborées au format SIG
#' @description Sauvegarde des tables élaborées dans un shape, dans un dossier Out.
#' @return La fonction exporte des shapes contenant les résultats par placettes.
#'
#' @param repPSDRF = répertoire de travail
#'
#' @author Bruciamacchie Max, Demets Valentin
#' 
#' @importFrom reshape2 dcast
#' @importFrom rgdal writeOGR
#' @importFrom rgdal readOGR
#' @importFrom sp coordinates<-
#' @importFrom sp proj4string<-
#' @importFrom sp CRS
#' @importFrom tools file_path_sans_ext
#' 
#' @export

psdrf_ShapesPlac <- function(repPSDRF) {
  # --- Définition nulle des variables utilisées --- ####
  TabPla <- NULL
  Dispositifs <- NULL
  NumDisp <- NULL
  psdrfPlaTot_ <- NULL
  psdrfPlaFpied_ <- NULL
  psdrfPlaTaillis_ <- NULL
  psdrfPlaBM_ <- NULL
  psdrfPlaTot_EssReg <- NULL
  psdrfPlaTot_Cat <- NULL
  NumPlac <- NULL
  
  # --- Choix du répertoire de travail --- ####
  setwd(repPSDRF)
  
  # --- Chargement des données --- ####
  dir.create("Out", showWarnings=F)
  load("Tables/psdrfCodes.RData")
  load("Tables/psdrfTablesElaboreesPlac.RData")
  for (i in 1:length(TabPla)) {
    assign(names(TabPla)[i],TabPla[[i]])
  }
  # Sécurité : tables nécessaires doivent être présentes :
  tNeed <- c("psdrfPlaTot_","psdrfPlaFpied_","psdrfPlaTaillis_","psdrfPlaBM_",
             "psdrfPlaTot_EssReg","psdrfPlaTot_Cat")
  if (!all(tNeed %in% names(TabPla))) {
    stop("Impossible de trouver les tables de r\u00E9sultats par placettes n\u00E9cessaires \u00E0 l'\u00E9dition des shapes .
         \nVeuillez cr\u00E9er ces tables dans l'agr\u00E9gation par placettes avant de pouvoir \u00E9diter les shapes.")
  }
  
  # --- Fonction écriture des résultats au format shape --- ####
  Ecriture <- function(shape,dirsave,layer) {
    shape$X <- as.numeric(shape$coords.x1)
    shape$Y <- as.numeric(shape$coords.x2)
    coordinates(shape) <- ~ X + Y
    proj4string(shape) <- CRS("+init=epsg:2154")
    writeOGR(shape, dsn=dirsave, layer=layer, driver="ESRI Shapefile", overwrite_layer=T) # Adresse à penser
  }
  
  ListShp <- tk_choose.files(caption = "Choix du/des shape(s) des placettes",
                             multi=T,
                             filters=matrix(c(".shp",".shp"),1,2, byrow = T))
  
  # ----- Lecture du 1er shape. Initialisation de la boucle for
  print(paste0("Lecture du shape : ",basename(file_path_sans_ext(ListShp[1]))))
  placettes_SHP <- readOGR(dsn=dirname(ListShp[1]),
                           layer=basename(file_path_sans_ext(ListShp[1])),
                           verbose=F,
                           stringsAsFactors=F)
  # ----- Vérification qu'on ait bien les champs NumDisp et NumPlac
  if (all(is.element(c("NumDisp","NumPlac"),names(placettes_SHP)))) {
    placettes_SHP <- placettes_SHP[,c("NumDisp","NumPlac")]
  } else {
    NumPlac0 <- tk_select.list(title="Les noms d'attribut du fichier placettes ne sont pas conformes.
                               Choisissez l'attribut de NumPlac",
                               choices=names(placettes_SHP@data),
                               multiple=F)
    NumDisp0 <- tk_select.list(title="Choisissez l'attribut de NumDisp",
                               choices=names(placettes_SHP@data),
                               multiple=F)
    placettes_SHP@data$NumPlac <- as.numeric(as.character(placettes_SHP@data[,NumPlac0]))
    placettes_SHP@data$NumDisp <- as.numeric(as.character(placettes_SHP@data[,NumDisp0]))
  }
  placettes_SHP <- placettes_SHP[,c("NumDisp","NumPlac")]
  Prblme_CRS <- c()
  
  placettes_SHP <- placettes_SHP[,c("NumDisp","NumPlac")]
  placettes_SHP@data <- mutate(placettes_SHP@data,
                               NumDisp=as.numeric(NumDisp),
                               NumPlac=as.character(NumPlac))
  
  if (length(ListShp) > 1) {
    pb <- tkProgressBar("Progression",
                        "Lecture des shapes de placettes en cours... (%)",
                        0, 100, width=500)
    for (shp in ListShp[-1]) {
      # ----- Lecture du shape
      print(paste0("Lecture du shape : ",basename(file_path_sans_ext(shp))))
      temp_placettes_SHP <- readOGR(dsn=dirname(shp),
                                    layer=basename(file_path_sans_ext(shp)),
                                    verbose=F,
                                    stringsAsFactors=F)
      
      # ----- Vérification qu'on ait bien les champs NumDisp et NumPlac
      if (all(!is.element("NumDisp",names(temp_placettes_SHP)))) {
        NumDisp0 <- tk_select.list(title=paste0("Le nom d'attribut des num\u00E9ros de dispositif n'est pas conforme dans le fichier de localisation :\n\n",
                                                basename(shp),
                                                "\n\n\n\nChoisissez l'attribut de NumDisp."),
                                   choices=names(temp_placettes_SHP@data),
                                   multiple=F)
        temp_placettes_SHP@data$NumDisp <- as.numeric(as.character(temp_placettes_SHP@data[,NumDisp0]))
      }
      if (all(!is.element("NumPlac",names(temp_placettes_SHP)))) {
        NumPlac0 <- tk_select.list(title=paste0("Le nom d'attribut des num\u00E9ros de placette n'est pas conforme dans le fichier de localisation :\n\n",
                                                basename(shp),
                                                "\n\n\n\nChoisissez l'attribut de NumPlac."),
                                   choices=names(temp_placettes_SHP@data),
                                   multiple=F)
        temp_placettes_SHP@data$NumPlac <- as.character(temp_placettes_SHP@data[,NumPlac0])
      }
      temp_placettes_SHP <- temp_placettes_SHP[,c("NumDisp","NumPlac")]
      temp_placettes_SHP@data <- mutate(temp_placettes_SHP@data,
                                        NumDisp=as.numeric(NumDisp),
                                        NumPlac=as.character(NumPlac))
      
      if (is.na(proj4string(temp_placettes_SHP))) {
        # ----- Vérification que NumDisp et NumPlac sont bien tous renseignés.
        pos <- which(is.na(placettes_SHP@data$NumDisp) | is.na(placettes_SHP@data$NumPlac))
        if (length(pos) > 0) {
          posVides1 <- which(is.na(placettes_SHP@data$NumDisp))
          posVides2 <- which(is.na(placettes_SHP@data$NumPlac))
          # Vides dans NumDisp
          if (length(posVides1) > 0) {
            tk_messageBox(type="ok",
                          message=paste0("Num\u00E9ro(s) de dispositif(s) vides(s) d\u00E9tect\u00E9(s) dans les placettes du shape : ",
                                         basename(file_path_sans_ext(shp)),
                                         ". Ces placettes seront ignor\u00E9es dans le fichier d'export"))
          }
          # Vides dans NumPlac
          if (length(posVides2) > 0) {
            tk_messageBox(type="ok",
                          message=paste0("Num\u00E9ro(s) de placette(s) vide(s) d\u00E9tect\u00E9(s) dans les placettes du shape : ",
                                         basename(file_path_sans_ext(shp)),
                                         ". Ces placettes seront ignor\u00E9es dans le fichier d'export"))
          }
        }
        
        Prblme_CRS <- c(Prblme_CRS, basename(file_path_sans_ext(shp)))
      } else {
        if (proj4string(temp_placettes_SHP) != proj4string(placettes_SHP)) {
          temp_placettes_SHP <- spTransform(temp_placettes_SHP, proj4string(placettes_SHP)) # CRS("+init=epsg:2154")
        }
        placettes_SHP <- rbind(placettes_SHP,temp_placettes_SHP)
        # distinct()
      }
      info <- round(match(shp,ListShp)/length(ListShp)*100)
      setTkProgressBar(pb, info, paste0("Lecture (",info," %)"),
                       paste0("Lecture des shapes de placettes en cours : ",
                              info,"% done"))
    }
    close(pb)
  }
  
  # ----- Rapport des projections manquantes :
  if (length(Prblme_CRS) > 0) {
    stop(paste0("Projection manquante pour le(s) shape(s) ",
                paste0(basename(file_path_sans_ext(Prblme_CRS)), collapse=", \n")))
  }
  
  # --- #
  Liste <- sort(unique(placettes_SHP$NumDisp))
  ListNom <- Dispositifs$Nom[match(Liste,Dispositifs$NumDisp)]
  
  # --- Sécurité : données présentes dans la base de données
  if (length(Liste) > 1) {
    Liste <- paste0(Liste,"-", ListNom)
    Msg_AllCheck <- "S\u00E9lectionner tous les dispositifs"
    Liste <- c(Msg_AllCheck,Liste)
    ListDisp <- tk_select.list(as.character(Liste), multiple = T,
                               title = "Choisir un ou plusieurs dispositifs")
    # --- #
    if (is.element(Msg_AllCheck,ListDisp)) {
      ListDisp=Liste[!Liste %in% Msg_AllCheck]
    }
    ListChoix <- str_sub(ListDisp,1,
                         str_locate(ListDisp,"-")[,1]-1)
    placettes_SHP <- placettes_SHP[placettes_SHP$NumDisp %in% ListChoix,]
  } else {
    ListDisp <- paste0(Liste,"-", ListNom)
  }
  # --- # Vérification que les données de Liste (shp) sont bien dans la base de données (shp)
  ListDisp_Tables <- c()
  for (i in 1:length(TabPla)) {
    ListDisp_Tables <- c(ListDisp_Tables, TabPla[[i]]$NumDisp)
  }
  ListDisp_Tables <- unique(ListDisp_Tables)
  pos <- which(!is.element(str_sub(ListDisp,1,str_locate(ListDisp,"-")[,1]-1),
                           ListDisp_Tables))
  if (length(pos) > 0) {
    tk_messageBox(type="ok",
                  message=paste0("Erreur : aucun r\u00E9sultat d'inventaire retrouv\u00E9 pour les dispositifs :\n",
                                 "\n",
                                 paste0(ListDisp[pos],collapse=",\n"),
                                 ".\n\nV\u00E9rifier que les donn\u00E9es d'inventaire ont bien \u00E9t\u00E9 import\u00E9es."))
    stop(paste0("Erreur : aucun r\u00E9sultat d'inventaire retrouv\u00E9 pour les dispositifs :\n",
                "\n",
                paste0(ListDisp[pos],collapse=",\n"),
                ".\n\nV\u00E9rifier que les donn\u00E9es d'inventaire ont bien \u00E9t\u00E9 import\u00E9es."))
  }
  
  placettes_DF <- cbind(placettes_SHP@data, placettes_SHP@coords)
  for (disp in ListDisp) {
    # Répertoire
    Choix <- as.numeric(str_sub(disp, 1, str_locate(disp, "-")[,1]-1)) #changement2
    Name <- str_sub(disp, str_locate(disp, "-")[,2]+1, -1)
    Name_rep <- gsub(" ", "", Name, fixed = T)
    Name_rep <- gsub("'", "", Name_rep, fixed = T)
    Name_rep <- str_replace_all(Name_rep, "\u00EA", "e")
    Name_rep <- str_replace_all(Name_rep, "\u00E2", "a")
    Name_rep <- str_replace_all(Name_rep, "\u00E9", "e")
    Name_rep <- str_replace_all(Name_rep, "\u00E8", "e")
    Name_rep <- str_replace_all(Name_rep, "\u00FB", "u")
    Name_rep <- str_replace_all(Name_rep, "\u00EE", "i")
    Name_rep <- str_replace_all(Name_rep, "\u00F4", "o")
    
    dir.create(paste0("Out/",Choix,"-",Name_rep), showWarnings = F)
    dir.create(paste0("Out/",Choix,"-",Name_rep,"/SIG"), showWarnings = F)
    dir.create(paste0("Out/",Choix,"-",Name_rep,"/SIG/Vecteurs"), showWarnings = F)
    # Répertoire sauvegarde shapes "résultats globaux"
    repGlobal_SIG <- paste0("Out/",Choix,"-",Name_rep,"/SIG/Vecteurs/GlobalForets")
    dir.create(repGlobal_SIG, showWarnings = F)
    # Répertoire sauvegarde shapes "résultats par composition"
    repCompo_SIG <- paste0("Out/",Choix,"-",Name_rep,"/SIG/Vecteurs/parComposition")
    dir.create(repCompo_SIG, showWarnings = F)
    # Répertoire sauvegarde shapes "résultats par catégories"
    repCat_SIG <- paste0("Out/",Choix,"-",Name_rep,"/SIG/Vecteurs/parCategories")
    dir.create(repCat_SIG, showWarnings = F)
    
    # sous-ensemble placettes
    plot <- filter(placettes_DF,
                   NumDisp==Choix) %>% 
      dplyr::distinct(NumDisp,NumPlac,.keep_all=T) %>% 
      # mutate(NumDisp=as.numeric(NumDisp),
      #        NumPlac=as.character(NumPlac),
      #        coords.x1=as.numeric(coords.x1),
      #        coords.x2=as.numeric(coords.x2))
      arrange(NumDisp,NumPlac)
    
    
    # --- Ecriture des résultats par ensembles (sans caractéristiques) --- ####
    # ----- Bois vivant total
    tab <- filter(psdrfPlaTot_,
                  NumDisp == Choix)
    CoucheDendro <- merge(plot, tab, by=c("NumDisp","NumPlac"), all.x=T)
    Ecriture(CoucheDendro, repGlobal_SIG, "ArbresVivants")
    
    # ----- Bois vivant franc-pied
    tab <- filter(psdrfPlaFpied_,
                  NumDisp == Choix)
    CoucheDendro <- merge(plot, tab, by=c("NumDisp","NumPlac"), all.x=T)
    Ecriture(CoucheDendro, repGlobal_SIG, "VivantFutaie")
    
    # ----- Bois vivant Taillis
    tab <- filter(psdrfPlaTaillis_,
                  NumDisp == Choix)
    CoucheDendro <- merge(plot, tab, by=c("NumDisp","NumPlac"), all.x=T)
    Ecriture(CoucheDendro, repGlobal_SIG, "VivantTaillis")
    
    # ----- Bois mort
    tab <- filter(psdrfPlaBM_,
                  NumDisp == Choix)
    CoucheDendro <- merge(plot, tab, by=c("NumDisp","NumPlac"), all.x=T)
    Ecriture(CoucheDendro, repGlobal_SIG, "BoisMort")
    
    
    # --- Ecriture des résultats par ensembles et par catégories de diamètre #####
    # ----- Gha
    tab <- filter(psdrfPlaTot_EssReg,
                  NumDisp == Choix) # Attention pas de distinction perches et précomptables
    tab <- dcast(tab,  NumDisp + NumPlac + Cycle ~ EssReg, value.var="Gha", na.rm=T)
    names(tab)[4:dim(tab)[2]] <- paste(names(tab[4:dim(tab)[2]]),"Gha",sep="_")
    
    CoucheCompoGha <- merge(plot, tab, all.x=T)
    Ecriture(CoucheCompoGha, repCompo_SIG, "CoucheCompoGha")
    
    # ----- Vha
    tab <- filter(psdrfPlaTot_EssReg,
                  NumDisp == Choix)
    tab <- dcast(tab,  NumDisp + NumPlac + Cycle ~ EssReg, value.var="Vha", na.rm=T)
    names(tab)[4:dim(tab)[2]] <- paste(names(tab[4:dim(tab)[2]]),"Vha",sep="_")
    CoucheCompoVha <- merge(plot, tab, all.x=T)
    CoucheCompoVha[is.na(CoucheCompoVha)] <- 0
    Ecriture(CoucheCompoVha, repCompo_SIG, "CoucheCompoVha")
    
    # ----- Nha
    tab <- filter(psdrfPlaTot_EssReg,
                  NumDisp == Choix)
    tab <- dcast(tab,  NumDisp + NumPlac + Cycle ~ EssReg, value.var="Nha", na.rm=T)
    names(tab)[4:dim(tab)[2]] <- paste(names(tab[4:dim(tab)[2]]),"Nha",sep="_")
    
    CoucheCompoNha <- merge(plot, tab, all.x=T)  # , by=c("NumDisp","NumPlac")
    Ecriture(CoucheCompoNha, repCompo_SIG, "CoucheCompoNha")
    
    
    # --- Ecriture des résultats par ensembles et par essences ####
    # ----- Gha
    tab <- filter(psdrfPlaTot_Cat,
                  NumDisp == Choix)
    tab <- dcast(tab,  NumDisp + NumPlac + Cycle ~ Cat, value.var="Gha", na.rm=T)
    names(tab)[4:dim(tab)[2]] <- paste(names(tab[4:dim(tab)[2]]),"Gha",sep="_")
    
    CoucheCatGha <- merge(plot, tab, all.x=T) #, by=c("NumDisp","NumPlac")
    Ecriture(CoucheCatGha, repCat_SIG, "CoucheCatGha")
    
    # ----- Vha
    tab <- filter(psdrfPlaTot_Cat,
                  NumDisp == Choix)
    tab <- dcast(tab,  NumDisp + NumPlac + Cycle ~ Cat, value.var="Vha", na.rm=T)
    names(tab)[4:dim(tab)[2]] <- paste(names(tab[4:dim(tab)[2]]),"Vha",sep="_")
    
    CoucheCatVha <- merge(plot, tab, all.x=T) #, by=c("NumDisp","NumPlac")
    CoucheCatVha[is.na(CoucheCatVha)] <- 0 #changement
    Ecriture(CoucheCatVha, repCat_SIG, "CoucheCatVha")
    
    # ----- Nha
    tab <- filter(psdrfPlaTot_Cat,
                  NumDisp == Choix)
    tab <- dcast(tab,  NumDisp + NumPlac + Cycle ~ Cat, value.var="Nha", na.rm=T)
    names(tab)[4:dim(tab)[2]] <- paste(names(tab[4:dim(tab)[2]]),"Nha",sep="_")
    
    CoucheCatNha <- merge(plot, tab, all.x=T) #, by=c("NumDisp","NumPlac")
    Ecriture(CoucheCatNha, repCat_SIG, "CoucheCatNha")
  }
  tk_messageBox(type="ok",
                message="Edition des shapes de r\u00E9sultats par placettes termin\u00E9e",
                icon="info")
}