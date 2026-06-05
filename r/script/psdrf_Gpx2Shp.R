#' Extraction et conversion des données de localisation des placettes PSDRF, depuis l'outil dendro2 vers
#' un format .shp
#' @description Cette fonction permet de convertir les fichiers .gpx issus de l'outil dendro2 et de les
#' convertir dans un format .shp conforme au package PermPSDRF.
#' @return La fonction retourne un ensemble de fichiers formant une couche SIG.
#'
#' @param repPSDRF = répertoire de travail
#'
#' @author Valentin DEMETS
#' @importFrom tcltk tk_choose.files
#' @importFrom tcltk tk_select.list
#' @importFrom tcltk tkProgressBar
#' @importFrom tcltk tk_messageBox
#' @importFrom rgdal readOGR
#' @importFrom rgdal writeOGR
#' @importFrom sp proj4string
#' @importFrom sp spTransform
#' @importFrom sp CRS
#' @export


psdrf_gpx2shp <- function(repPSDRF) {
  # Choix du répertoire de travail :
  setwd(repPSDRF)
  # Définition du répertoire de sauvegarde :
  dirsave <- paste0(repPSDRF,"/Out/SIG/Reecriture/Placettes")
  # Choix du fichier .gpx à convertir :
  ListFile <- tk_choose.files(default="",
                              caption="Choix du/des fichier(s) .gpx \u00E0 convertir",
                              multi=T)

  # Plac_GPX <- readGPX(ListFile, metadata = TRUE, bounds = TRUE,
  #         waypoints = TRUE, tracks = TRUE, routes = TRUE)
  # ConvertGPXFiles("SampleWaypointsOnlyNoOutliers.gpx","SampleWaypointsOut.csv","w")
  # gpx.raw <- readGPS(i = "gpx", f = ListFile, type="w")
  placettes_SHP <- readOGR(dsn = ListFile[1], layer="waypoints")
  placettes_SHP <- placettes_SHP[,c("NumDisp","NumPlac","Latitude","Longitude")]

  if (length(ListFile) > 0) {
      pb <- tkProgressBar("Progression",
                          "Conversion des gpx en cours... (%)",
                          0, 100, width=500)
      for (shp in ListFile[-1]) {
        # ----- Lecture du shape
        temp_placettes_SHP <- readOGR(dsn=shp, layer="waypoints")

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
        temp_placettes_SHP <- temp_placettes_SHP[,c("NumDisp","NumPlac","Latitude","Longitude")]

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
        }
        info <- round(match(shp,ListFile)/length(ListFile)*100)
        setTkProgressBar(pb, info, paste0("Lecture (",info," %)"),
                         paste0("Lecture des shapes de placettes en cours : ",
                                info,"% done"))
      }
      close(pb)
  }

  placettes_SHP <- spTransform(placettes_SHP, CRS("+init=epsg:2154"))

  writeOGR(placettes_SHP, dsn=dirsave,
           layer="Plac_PSDRFTablette_L93", driver="ESRI Shapefile", overwrite_layer=T)
  tk_messageBox(type="ok",
                message=paste0("Fichier converti au format shape (Lambert 93) \u00E0 l'emplacement : ",dirsave),
                icon="info")

}
