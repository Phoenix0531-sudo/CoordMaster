# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'ui.ui'
##
## Created by: Qt User Interface Compiler version 6.12.0
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QAction, QBrush, QColor, QConicalGradient,
    QCursor, QFont, QFontDatabase, QGradient,
    QIcon, QImage, QKeySequence, QLinearGradient,
    QPainter, QPalette, QPixmap, QRadialGradient,
    QTransform)
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QGroupBox,
    QHBoxLayout, QLabel, QLineEdit, QMainWindow,
    QMenu, QMenuBar, QPushButton, QRadioButton,
    QSizePolicy, QSpacerItem, QStackedWidget, QVBoxLayout,
    QWidget)

class Ui_COORD(object):
    def setupUi(self, COORD):
        if not COORD.objectName():
            COORD.setObjectName(u"COORD")
        COORD.resize(960, 700)
        self.new_build = QAction(COORD)
        self.new_build.setObjectName(u"new_build")
        self.open = QAction(COORD)
        self.open.setObjectName(u"open")
        self.save = QAction(COORD)
        self.save.setObjectName(u"save")
        self.save_as = QAction(COORD)
        self.save_as.setObjectName(u"save_as")
        self.ellipsoid_management = QAction(COORD)
        self.ellipsoid_management.setObjectName(u"ellipsoid_management")
        self.quit = QAction(COORD)
        self.quit.setObjectName(u"quit")
        self.map_projection = QAction(COORD)
        self.map_projection.setObjectName(u"map_projection")
        self.ellipsoid_trans = QAction(COORD)
        self.ellipsoid_trans.setObjectName(u"ellipsoid_trans")
        self.plane_trans = QAction(COORD)
        self.plane_trans.setObjectName(u"plane_trans")
        self.height_fit = QAction(COORD)
        self.height_fit.setObjectName(u"height_fit")
        self.ITRF_frame = QAction(COORD)
        self.ITRF_frame.setObjectName(u"ITRF_frame")
        self.calculate4 = QAction(COORD)
        self.calculate4.setObjectName(u"calculate4")
        self.calculate3 = QAction(COORD)
        self.calculate3.setObjectName(u"calculate3")
        self.calculate7 = QAction(COORD)
        self.calculate7.setObjectName(u"calculate7")
        self.tape_change = QAction(COORD)
        self.tape_change.setObjectName(u"tape_change")
        self.concern = QAction(COORD)
        self.concern.setObjectName(u"concern")
        self.help = QAction(COORD)
        self.help.setObjectName(u"help")
        self.centralwidget = QWidget(COORD)
        self.centralwidget.setObjectName(u"centralwidget")
        self.workspaceLayout = QVBoxLayout(self.centralwidget)
        self.workspaceLayout.setSpacing(14)
        self.workspaceLayout.setObjectName(u"workspaceLayout")
        self.workspaceLayout.setContentsMargins(20, 18, 20, 18)
        self.navigationRow = QHBoxLayout()
        self.navigationRow.setObjectName(u"navigationRow")
        self.workspaceTitle = QLabel(self.centralwidget)
        self.workspaceTitle.setObjectName(u"workspaceTitle")

        self.navigationRow.addWidget(self.workspaceTitle)

        self.navigationActions = QHBoxLayout()
        self.navigationActions.setObjectName(u"navigationActions")
        self.navigationSpace = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.navigationActions.addItem(self.navigationSpace)

        self.batchNavigation = QPushButton(self.centralwidget)
        self.batchNavigation.setObjectName(u"batchNavigation")

        self.navigationActions.addWidget(self.batchNavigation)

        self.mapNavigation = QPushButton(self.centralwidget)
        self.mapNavigation.setObjectName(u"mapNavigation")
        self.mapNavigation.setCheckable(True)

        self.navigationActions.addWidget(self.mapNavigation)

        self.settingsNavigation = QPushButton(self.centralwidget)
        self.settingsNavigation.setObjectName(u"settingsNavigation")

        self.navigationActions.addWidget(self.settingsNavigation)

        self.helpNavigation = QPushButton(self.centralwidget)
        self.helpNavigation.setObjectName(u"helpNavigation")

        self.navigationActions.addWidget(self.helpNavigation)


        self.navigationRow.addLayout(self.navigationActions)


        self.workspaceLayout.addLayout(self.navigationRow)

        self.crsSectionTitle = QLabel(self.centralwidget)
        self.crsSectionTitle.setObjectName(u"crsSectionTitle")

        self.workspaceLayout.addWidget(self.crsSectionTitle)

        self.crsSelection = QHBoxLayout()
        self.crsSelection.setObjectName(u"crsSelection")
        self.sourceCrsColumn = QVBoxLayout()
        self.sourceCrsColumn.setObjectName(u"sourceCrsColumn")
        self.sourceCrsLabel = QLabel(self.centralwidget)
        self.sourceCrsLabel.setObjectName(u"sourceCrsLabel")

        self.sourceCrsColumn.addWidget(self.sourceCrsLabel)

        self.sourceCrs = QPushButton(self.centralwidget)
        self.sourceCrs.setObjectName(u"sourceCrs")

        self.sourceCrsColumn.addWidget(self.sourceCrs)


        self.crsSelection.addLayout(self.sourceCrsColumn)

        self.swapCrs = QPushButton(self.centralwidget)
        self.swapCrs.setObjectName(u"swapCrs")

        self.crsSelection.addWidget(self.swapCrs)

        self.targetCrsColumn = QVBoxLayout()
        self.targetCrsColumn.setObjectName(u"targetCrsColumn")
        self.targetCrsLabel = QLabel(self.centralwidget)
        self.targetCrsLabel.setObjectName(u"targetCrsLabel")

        self.targetCrsColumn.addWidget(self.targetCrsLabel)

        self.targetCrs = QPushButton(self.centralwidget)
        self.targetCrs.setObjectName(u"targetCrs")

        self.targetCrsColumn.addWidget(self.targetCrs)


        self.crsSelection.addLayout(self.targetCrsColumn)


        self.workspaceLayout.addLayout(self.crsSelection)

        self.coordinateColumns = QHBoxLayout()
        self.coordinateColumns.setObjectName(u"coordinateColumns")
        self.sourceColumn = QVBoxLayout()
        self.sourceColumn.setObjectName(u"sourceColumn")
        self.choose_origin = QGroupBox(self.centralwidget)
        self.choose_origin.setObjectName(u"choose_origin")
        self.verticalLayout = QVBoxLayout(self.choose_origin)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.choose_origin_ECEF = QRadioButton(self.choose_origin)
        self.choose_origin_ECEF.setObjectName(u"choose_origin_ECEF")
        self.choose_origin_ECEF.setChecked(True)

        self.verticalLayout.addWidget(self.choose_origin_ECEF)

        self.GCS_module_1 = QHBoxLayout()
        self.GCS_module_1.setObjectName(u"GCS_module_1")
        self.GCS_1 = QRadioButton(self.choose_origin)
        self.GCS_1.setObjectName(u"GCS_1")

        self.GCS_module_1.addWidget(self.GCS_1)

        self.GCS_unit_1 = QComboBox(self.choose_origin)
        self.GCS_unit_1.addItem("")
        self.GCS_unit_1.addItem("")
        self.GCS_unit_1.addItem("")
        self.GCS_unit_1.addItem("")
        self.GCS_unit_1.addItem("")
        self.GCS_unit_1.addItem("")
        self.GCS_unit_1.addItem("")
        self.GCS_unit_1.addItem("")
        self.GCS_unit_1.setObjectName(u"GCS_unit_1")

        self.GCS_module_1.addWidget(self.GCS_unit_1)


        self.verticalLayout.addLayout(self.GCS_module_1)

        self.choose_origin_PCS = QRadioButton(self.choose_origin)
        self.choose_origin_PCS.setObjectName(u"choose_origin_PCS")

        self.verticalLayout.addWidget(self.choose_origin_PCS)


        self.sourceColumn.addWidget(self.choose_origin)

        self.sourceEllipsoid = QHBoxLayout()
        self.sourceEllipsoid.setObjectName(u"sourceEllipsoid")
        self.label = QLabel(self.centralwidget)
        self.label.setObjectName(u"label")

        self.sourceEllipsoid.addWidget(self.label)

        self.comboBox_3 = QComboBox(self.centralwidget)
        self.comboBox_3.addItem("")
        self.comboBox_3.addItem("")
        self.comboBox_3.addItem("")
        self.comboBox_3.addItem("")
        self.comboBox_3.setObjectName(u"comboBox_3")

        self.sourceEllipsoid.addWidget(self.comboBox_3)


        self.sourceColumn.addLayout(self.sourceEllipsoid)

        self.input_origin = QGroupBox(self.centralwidget)
        self.input_origin.setObjectName(u"input_origin")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.input_origin.sizePolicy().hasHeightForWidth())
        self.input_origin.setSizePolicy(sizePolicy)
        self.input_originFlow = QVBoxLayout(self.input_origin)
        self.input_originFlow.setObjectName(u"input_originFlow")
        self.stackedWidget_1 = QStackedWidget(self.input_origin)
        self.stackedWidget_1.setObjectName(u"stackedWidget_1")
        self.input_ECEF = QWidget()
        self.input_ECEF.setObjectName(u"input_ECEF")
        self.input_ECEFFlow = QVBoxLayout(self.input_ECEF)
        self.input_ECEFFlow.setObjectName(u"input_ECEFFlow")
        self.layoutWidget = QWidget(self.input_ECEF)
        self.layoutWidget.setObjectName(u"layoutWidget")
        self.verticalLayout_5 = QVBoxLayout(self.layoutWidget)
        self.verticalLayout_5.setObjectName(u"verticalLayout_5")
        self.verticalLayout_5.setContentsMargins(0, 0, 0, 0)
        self.horizontalLayout_4 = QHBoxLayout()
        self.horizontalLayout_4.setObjectName(u"horizontalLayout_4")
        self.label_3 = QLabel(self.layoutWidget)
        self.label_3.setObjectName(u"label_3")

        self.horizontalLayout_4.addWidget(self.label_3)

        self.lineEdit = QLineEdit(self.layoutWidget)
        self.lineEdit.setObjectName(u"lineEdit")

        self.horizontalLayout_4.addWidget(self.lineEdit)


        self.verticalLayout_5.addLayout(self.horizontalLayout_4)

        self.horizontalLayout_7 = QHBoxLayout()
        self.horizontalLayout_7.setObjectName(u"horizontalLayout_7")
        self.label_6 = QLabel(self.layoutWidget)
        self.label_6.setObjectName(u"label_6")

        self.horizontalLayout_7.addWidget(self.label_6)

        self.lineEdit_4 = QLineEdit(self.layoutWidget)
        self.lineEdit_4.setObjectName(u"lineEdit_4")

        self.horizontalLayout_7.addWidget(self.lineEdit_4)


        self.verticalLayout_5.addLayout(self.horizontalLayout_7)

        self.horizontalLayout_8 = QHBoxLayout()
        self.horizontalLayout_8.setObjectName(u"horizontalLayout_8")
        self.label_7 = QLabel(self.layoutWidget)
        self.label_7.setObjectName(u"label_7")

        self.horizontalLayout_8.addWidget(self.label_7)

        self.lineEdit_5 = QLineEdit(self.layoutWidget)
        self.lineEdit_5.setObjectName(u"lineEdit_5")

        self.horizontalLayout_8.addWidget(self.lineEdit_5)


        self.verticalLayout_5.addLayout(self.horizontalLayout_8)


        self.input_ECEFFlow.addWidget(self.layoutWidget)

        self.stackedWidget_1.addWidget(self.input_ECEF)
        self.input_GCS = QWidget()
        self.input_GCS.setObjectName(u"input_GCS")
        self.input_GCSFlow = QVBoxLayout(self.input_GCS)
        self.input_GCSFlow.setObjectName(u"input_GCSFlow")
        self.layoutWidget_3 = QWidget(self.input_GCS)
        self.layoutWidget_3.setObjectName(u"layoutWidget_3")
        self.verticalLayout_6 = QVBoxLayout(self.layoutWidget_3)
        self.verticalLayout_6.setObjectName(u"verticalLayout_6")
        self.verticalLayout_6.setContentsMargins(0, 0, 0, 0)
        self.horizontalLayout_9 = QHBoxLayout()
        self.horizontalLayout_9.setObjectName(u"horizontalLayout_9")
        self.label_8 = QLabel(self.layoutWidget_3)
        self.label_8.setObjectName(u"label_8")

        self.horizontalLayout_9.addWidget(self.label_8)

        self.lineEdit_6 = QLineEdit(self.layoutWidget_3)
        self.lineEdit_6.setObjectName(u"lineEdit_6")

        self.horizontalLayout_9.addWidget(self.lineEdit_6)


        self.verticalLayout_6.addLayout(self.horizontalLayout_9)

        self.horizontalLayout_10 = QHBoxLayout()
        self.horizontalLayout_10.setObjectName(u"horizontalLayout_10")
        self.label_9 = QLabel(self.layoutWidget_3)
        self.label_9.setObjectName(u"label_9")

        self.horizontalLayout_10.addWidget(self.label_9)

        self.lineEdit_7 = QLineEdit(self.layoutWidget_3)
        self.lineEdit_7.setObjectName(u"lineEdit_7")

        self.horizontalLayout_10.addWidget(self.lineEdit_7)


        self.verticalLayout_6.addLayout(self.horizontalLayout_10)

        self.horizontalLayout_11 = QHBoxLayout()
        self.horizontalLayout_11.setObjectName(u"horizontalLayout_11")
        self.label_10 = QLabel(self.layoutWidget_3)
        self.label_10.setObjectName(u"label_10")

        self.horizontalLayout_11.addWidget(self.label_10)

        self.lineEdit_8 = QLineEdit(self.layoutWidget_3)
        self.lineEdit_8.setObjectName(u"lineEdit_8")

        self.horizontalLayout_11.addWidget(self.lineEdit_8)


        self.verticalLayout_6.addLayout(self.horizontalLayout_11)


        self.input_GCSFlow.addWidget(self.layoutWidget_3)

        self.stackedWidget_1.addWidget(self.input_GCS)
        self.input_PCS = QWidget()
        self.input_PCS.setObjectName(u"input_PCS")
        self.input_PCSFlow = QVBoxLayout(self.input_PCS)
        self.input_PCSFlow.setObjectName(u"input_PCSFlow")
        self.layoutWidget_4 = QWidget(self.input_PCS)
        self.layoutWidget_4.setObjectName(u"layoutWidget_4")
        self.verticalLayout_7 = QVBoxLayout(self.layoutWidget_4)
        self.verticalLayout_7.setObjectName(u"verticalLayout_7")
        self.verticalLayout_7.setContentsMargins(0, 0, 0, 0)
        self.horizontalLayout = QHBoxLayout()
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.label_4 = QLabel(self.layoutWidget_4)
        self.label_4.setObjectName(u"label_4")
        self.label_4.setEnabled(True)

        self.horizontalLayout.addWidget(self.label_4)

        self.comboBox_5 = QComboBox(self.layoutWidget_4)
        self.comboBox_5.addItem("")
        self.comboBox_5.addItem("")
        self.comboBox_5.addItem("")
        self.comboBox_5.addItem("")
        self.comboBox_5.setObjectName(u"comboBox_5")

        self.horizontalLayout.addWidget(self.comboBox_5)


        self.verticalLayout_7.addLayout(self.horizontalLayout)

        self.horizontalLayout_12 = QHBoxLayout()
        self.horizontalLayout_12.setObjectName(u"horizontalLayout_12")
        self.label_11 = QLabel(self.layoutWidget_4)
        self.label_11.setObjectName(u"label_11")

        self.horizontalLayout_12.addWidget(self.label_11)

        self.lineEdit_9 = QLineEdit(self.layoutWidget_4)
        self.lineEdit_9.setObjectName(u"lineEdit_9")

        self.horizontalLayout_12.addWidget(self.lineEdit_9)


        self.verticalLayout_7.addLayout(self.horizontalLayout_12)

        self.horizontalLayout_13 = QHBoxLayout()
        self.horizontalLayout_13.setObjectName(u"horizontalLayout_13")
        self.label_12 = QLabel(self.layoutWidget_4)
        self.label_12.setObjectName(u"label_12")

        self.horizontalLayout_13.addWidget(self.label_12)

        self.lineEdit_10 = QLineEdit(self.layoutWidget_4)
        self.lineEdit_10.setObjectName(u"lineEdit_10")

        self.horizontalLayout_13.addWidget(self.lineEdit_10)


        self.verticalLayout_7.addLayout(self.horizontalLayout_13)


        self.input_PCSFlow.addWidget(self.layoutWidget_4)

        self.stackedWidget_1.addWidget(self.input_PCS)

        self.input_originFlow.addWidget(self.stackedWidget_1)


        self.sourceColumn.addWidget(self.input_origin)


        self.coordinateColumns.addLayout(self.sourceColumn)

        self.targetColumn = QVBoxLayout()
        self.targetColumn.setObjectName(u"targetColumn")
        self.choose_target = QGroupBox(self.centralwidget)
        self.choose_target.setObjectName(u"choose_target")
        self.verticalLayout_2 = QVBoxLayout(self.choose_target)
        self.verticalLayout_2.setObjectName(u"verticalLayout_2")
        self.choose_target_ECEF = QRadioButton(self.choose_target)
        self.choose_target_ECEF.setObjectName(u"choose_target_ECEF")
        self.choose_target_ECEF.setChecked(True)

        self.verticalLayout_2.addWidget(self.choose_target_ECEF)

        self.GCS_module_2 = QHBoxLayout()
        self.GCS_module_2.setObjectName(u"GCS_module_2")
        self.GCS_2 = QRadioButton(self.choose_target)
        self.GCS_2.setObjectName(u"GCS_2")

        self.GCS_module_2.addWidget(self.GCS_2)

        self.GCS_unit_2 = QComboBox(self.choose_target)
        self.GCS_unit_2.addItem("")
        self.GCS_unit_2.addItem("")
        self.GCS_unit_2.addItem("")
        self.GCS_unit_2.addItem("")
        self.GCS_unit_2.addItem("")
        self.GCS_unit_2.addItem("")
        self.GCS_unit_2.addItem("")
        self.GCS_unit_2.addItem("")
        self.GCS_unit_2.setObjectName(u"GCS_unit_2")

        self.GCS_module_2.addWidget(self.GCS_unit_2)


        self.verticalLayout_2.addLayout(self.GCS_module_2)

        self.choose_target_PCS = QRadioButton(self.choose_target)
        self.choose_target_PCS.setObjectName(u"choose_target_PCS")

        self.verticalLayout_2.addWidget(self.choose_target_PCS)


        self.targetColumn.addWidget(self.choose_target)

        self.targetEllipsoid = QHBoxLayout()
        self.targetEllipsoid.setObjectName(u"targetEllipsoid")
        self.label_2 = QLabel(self.centralwidget)
        self.label_2.setObjectName(u"label_2")

        self.targetEllipsoid.addWidget(self.label_2)

        self.comboBox_4 = QComboBox(self.centralwidget)
        self.comboBox_4.addItem("")
        self.comboBox_4.addItem("")
        self.comboBox_4.addItem("")
        self.comboBox_4.addItem("")
        self.comboBox_4.setObjectName(u"comboBox_4")

        self.targetEllipsoid.addWidget(self.comboBox_4)


        self.targetColumn.addLayout(self.targetEllipsoid)

        self.output_target = QGroupBox(self.centralwidget)
        self.output_target.setObjectName(u"output_target")
        sizePolicy.setHeightForWidth(self.output_target.sizePolicy().hasHeightForWidth())
        self.output_target.setSizePolicy(sizePolicy)
        self.output_targetFlow = QVBoxLayout(self.output_target)
        self.output_targetFlow.setObjectName(u"output_targetFlow")
        self.stackedWidget_2 = QStackedWidget(self.output_target)
        self.stackedWidget_2.setObjectName(u"stackedWidget_2")
        self.output_ECEF = QWidget()
        self.output_ECEF.setObjectName(u"output_ECEF")
        self.output_ECEFFlow = QVBoxLayout(self.output_ECEF)
        self.output_ECEFFlow.setObjectName(u"output_ECEFFlow")
        self.layoutWidget_5 = QWidget(self.output_ECEF)
        self.layoutWidget_5.setObjectName(u"layoutWidget_5")
        self.verticalLayout_8 = QVBoxLayout(self.layoutWidget_5)
        self.verticalLayout_8.setObjectName(u"verticalLayout_8")
        self.verticalLayout_8.setContentsMargins(0, 0, 0, 0)
        self.horizontalLayout_15 = QHBoxLayout()
        self.horizontalLayout_15.setObjectName(u"horizontalLayout_15")
        self.label_14 = QLabel(self.layoutWidget_5)
        self.label_14.setObjectName(u"label_14")

        self.horizontalLayout_15.addWidget(self.label_14)

        self.lineEdit_12 = QLineEdit(self.layoutWidget_5)
        self.lineEdit_12.setObjectName(u"lineEdit_12")

        self.horizontalLayout_15.addWidget(self.lineEdit_12)


        self.verticalLayout_8.addLayout(self.horizontalLayout_15)

        self.horizontalLayout_16 = QHBoxLayout()
        self.horizontalLayout_16.setObjectName(u"horizontalLayout_16")
        self.label_15 = QLabel(self.layoutWidget_5)
        self.label_15.setObjectName(u"label_15")

        self.horizontalLayout_16.addWidget(self.label_15)

        self.lineEdit_13 = QLineEdit(self.layoutWidget_5)
        self.lineEdit_13.setObjectName(u"lineEdit_13")

        self.horizontalLayout_16.addWidget(self.lineEdit_13)


        self.verticalLayout_8.addLayout(self.horizontalLayout_16)

        self.horizontalLayout_17 = QHBoxLayout()
        self.horizontalLayout_17.setObjectName(u"horizontalLayout_17")
        self.label_16 = QLabel(self.layoutWidget_5)
        self.label_16.setObjectName(u"label_16")

        self.horizontalLayout_17.addWidget(self.label_16)

        self.lineEdit_14 = QLineEdit(self.layoutWidget_5)
        self.lineEdit_14.setObjectName(u"lineEdit_14")

        self.horizontalLayout_17.addWidget(self.lineEdit_14)


        self.verticalLayout_8.addLayout(self.horizontalLayout_17)


        self.output_ECEFFlow.addWidget(self.layoutWidget_5)

        self.stackedWidget_2.addWidget(self.output_ECEF)
        self.output_GCS = QWidget()
        self.output_GCS.setObjectName(u"output_GCS")
        self.output_GCSFlow = QVBoxLayout(self.output_GCS)
        self.output_GCSFlow.setObjectName(u"output_GCSFlow")
        self.layoutWidget_6 = QWidget(self.output_GCS)
        self.layoutWidget_6.setObjectName(u"layoutWidget_6")
        self.verticalLayout_9 = QVBoxLayout(self.layoutWidget_6)
        self.verticalLayout_9.setObjectName(u"verticalLayout_9")
        self.verticalLayout_9.setContentsMargins(0, 0, 0, 0)
        self.horizontalLayout_18 = QHBoxLayout()
        self.horizontalLayout_18.setObjectName(u"horizontalLayout_18")
        self.label_17 = QLabel(self.layoutWidget_6)
        self.label_17.setObjectName(u"label_17")

        self.horizontalLayout_18.addWidget(self.label_17)

        self.lineEdit_15 = QLineEdit(self.layoutWidget_6)
        self.lineEdit_15.setObjectName(u"lineEdit_15")

        self.horizontalLayout_18.addWidget(self.lineEdit_15)


        self.verticalLayout_9.addLayout(self.horizontalLayout_18)

        self.horizontalLayout_19 = QHBoxLayout()
        self.horizontalLayout_19.setObjectName(u"horizontalLayout_19")
        self.label_18 = QLabel(self.layoutWidget_6)
        self.label_18.setObjectName(u"label_18")

        self.horizontalLayout_19.addWidget(self.label_18)

        self.lineEdit_16 = QLineEdit(self.layoutWidget_6)
        self.lineEdit_16.setObjectName(u"lineEdit_16")

        self.horizontalLayout_19.addWidget(self.lineEdit_16)


        self.verticalLayout_9.addLayout(self.horizontalLayout_19)

        self.horizontalLayout_20 = QHBoxLayout()
        self.horizontalLayout_20.setObjectName(u"horizontalLayout_20")
        self.label_19 = QLabel(self.layoutWidget_6)
        self.label_19.setObjectName(u"label_19")

        self.horizontalLayout_20.addWidget(self.label_19)

        self.lineEdit_17 = QLineEdit(self.layoutWidget_6)
        self.lineEdit_17.setObjectName(u"lineEdit_17")

        self.horizontalLayout_20.addWidget(self.lineEdit_17)


        self.verticalLayout_9.addLayout(self.horizontalLayout_20)


        self.output_GCSFlow.addWidget(self.layoutWidget_6)

        self.stackedWidget_2.addWidget(self.output_GCS)
        self.output_PCS = QWidget()
        self.output_PCS.setObjectName(u"output_PCS")
        self.output_PCSFlow = QVBoxLayout(self.output_PCS)
        self.output_PCSFlow.setObjectName(u"output_PCSFlow")
        self.targetProjectedFields = QWidget(self.output_PCS)
        self.targetProjectedFields.setObjectName(u"targetProjectedFields")
        self.verticalLayout_3 = QVBoxLayout(self.targetProjectedFields)
        self.verticalLayout_3.setObjectName(u"verticalLayout_3")
        self.verticalLayout_3.setContentsMargins(0, 0, 0, 0)
        self.horizontalLayout_2 = QHBoxLayout()
        self.horizontalLayout_2.setObjectName(u"horizontalLayout_2")
        self.label_5 = QLabel(self.targetProjectedFields)
        self.label_5.setObjectName(u"label_5")

        self.horizontalLayout_2.addWidget(self.label_5)

        self.comboBox_6 = QComboBox(self.targetProjectedFields)
        self.comboBox_6.addItem("")
        self.comboBox_6.addItem("")
        self.comboBox_6.addItem("")
        self.comboBox_6.addItem("")
        self.comboBox_6.setObjectName(u"comboBox_6")

        self.horizontalLayout_2.addWidget(self.comboBox_6)


        self.verticalLayout_3.addLayout(self.horizontalLayout_2)

        self.horizontalLayout_21 = QHBoxLayout()
        self.horizontalLayout_21.setObjectName(u"horizontalLayout_21")
        self.label_20 = QLabel(self.targetProjectedFields)
        self.label_20.setObjectName(u"label_20")

        self.horizontalLayout_21.addWidget(self.label_20)

        self.lineEdit_18 = QLineEdit(self.targetProjectedFields)
        self.lineEdit_18.setObjectName(u"lineEdit_18")

        self.horizontalLayout_21.addWidget(self.lineEdit_18)


        self.verticalLayout_3.addLayout(self.horizontalLayout_21)

        self.horizontalLayout_22 = QHBoxLayout()
        self.horizontalLayout_22.setObjectName(u"horizontalLayout_22")
        self.label_21 = QLabel(self.targetProjectedFields)
        self.label_21.setObjectName(u"label_21")

        self.horizontalLayout_22.addWidget(self.label_21)

        self.lineEdit_19 = QLineEdit(self.targetProjectedFields)
        self.lineEdit_19.setObjectName(u"lineEdit_19")

        self.horizontalLayout_22.addWidget(self.lineEdit_19)


        self.verticalLayout_3.addLayout(self.horizontalLayout_22)

        self.projectedHeightRow = QHBoxLayout()
        self.projectedHeightRow.setObjectName(u"projectedHeightRow")
        self.projectedHeightLabel = QLabel(self.targetProjectedFields)
        self.projectedHeightLabel.setObjectName(u"projectedHeightLabel")

        self.projectedHeightRow.addWidget(self.projectedHeightLabel)

        self.projectedHeight = QLineEdit(self.targetProjectedFields)
        self.projectedHeight.setObjectName(u"projectedHeight")
        self.projectedHeight.setReadOnly(True)

        self.projectedHeightRow.addWidget(self.projectedHeight)


        self.verticalLayout_3.addLayout(self.projectedHeightRow)


        self.output_PCSFlow.addWidget(self.targetProjectedFields)

        self.stackedWidget_2.addWidget(self.output_PCS)

        self.output_targetFlow.addWidget(self.stackedWidget_2)


        self.targetColumn.addWidget(self.output_target)


        self.coordinateColumns.addLayout(self.targetColumn)


        self.workspaceLayout.addLayout(self.coordinateColumns)

        self.actionRow = QHBoxLayout()
        self.actionRow.setObjectName(u"actionRow")
        self.actionSpace = QSpacerItem(20, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.actionRow.addItem(self.actionSpace)

        self.pushButton = QPushButton(self.centralwidget)
        self.pushButton.setObjectName(u"pushButton")
        self.pushButton.setMinimumSize(QSize(154, 36))

        self.actionRow.addWidget(self.pushButton)

        self.copyResult = QPushButton(self.centralwidget)
        self.copyResult.setObjectName(u"copyResult")
        self.copyResult.setMinimumSize(QSize(138, 36))

        self.actionRow.addWidget(self.copyResult)


        self.workspaceLayout.addLayout(self.actionRow)

        self.detailsToggle = QPushButton(self.centralwidget)
        self.detailsToggle.setObjectName(u"detailsToggle")
        self.detailsToggle.setCheckable(True)

        self.workspaceLayout.addWidget(self.detailsToggle)

        self.operationStatus = QLabel(self.centralwidget)
        self.operationStatus.setObjectName(u"operationStatus")
        self.operationStatus.setWordWrap(True)

        self.workspaceLayout.addWidget(self.operationStatus)

        self.workspaceBottomSpace = QSpacerItem(20, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.workspaceLayout.addItem(self.workspaceBottomSpace)

        self.coordinate_conversion = QGroupBox(self.centralwidget)
        self.coordinate_conversion.setObjectName(u"coordinate_conversion")
        self.verticalLayout_4 = QVBoxLayout(self.coordinate_conversion)
        self.verticalLayout_4.setObjectName(u"verticalLayout_4")
        self.sevenTrans = QCheckBox(self.coordinate_conversion)
        self.sevenTrans.setObjectName(u"sevenTrans")

        self.verticalLayout_4.addWidget(self.sevenTrans)

        self.planeTrans = QCheckBox(self.coordinate_conversion)
        self.planeTrans.setObjectName(u"planeTrans")

        self.verticalLayout_4.addWidget(self.planeTrans)

        self.heightFit = QCheckBox(self.coordinate_conversion)
        self.heightFit.setObjectName(u"heightFit")

        self.verticalLayout_4.addWidget(self.heightFit)


        self.workspaceLayout.addWidget(self.coordinate_conversion)

        COORD.setCentralWidget(self.centralwidget)
        self.menubar = QMenuBar(COORD)
        self.menubar.setObjectName(u"menubar")
        self.menubar.setGeometry(QRect(0, 0, 481, 22))
        self.menu = QMenu(self.menubar)
        self.menu.setObjectName(u"menu")
        self.menu_2 = QMenu(self.menubar)
        self.menu_2.setObjectName(u"menu_2")
        self.menu_3 = QMenu(self.menubar)
        self.menu_3.setObjectName(u"menu_3")
        COORD.setMenuBar(self.menubar)

        self.menubar.addAction(self.menu.menuAction())
        self.menubar.addAction(self.menu_2.menuAction())
        self.menubar.addAction(self.menu_3.menuAction())
        self.menu.addAction(self.new_build)
        self.menu.addAction(self.open)
        self.menu.addAction(self.save)
        self.menu.addAction(self.save_as)
        self.menu.addSeparator()
        self.menu.addAction(self.ellipsoid_management)
        self.menu.addSeparator()
        self.menu.addAction(self.quit)
        self.menu_2.addAction(self.map_projection)
        self.menu_2.addAction(self.ellipsoid_trans)
        self.menu_2.addAction(self.plane_trans)
        self.menu_2.addAction(self.height_fit)
        self.menu_2.addAction(self.ITRF_frame)
        self.menu_2.addSeparator()
        self.menu_2.addAction(self.calculate4)
        self.menu_2.addAction(self.calculate3)
        self.menu_2.addAction(self.calculate7)
        self.menu_2.addAction(self.tape_change)
        self.menu_3.addAction(self.concern)
        self.menu_3.addAction(self.help)

        self.retranslateUi(COORD)

        self.stackedWidget_1.setCurrentIndex(0)
        self.stackedWidget_2.setCurrentIndex(0)


        QMetaObject.connectSlotsByName(COORD)
    # setupUi

    def retranslateUi(self, COORD):
        COORD.setWindowTitle(QCoreApplication.translate("COORD", u"CoordMaster", None))
        self.new_build.setText(QCoreApplication.translate("COORD", u"\u65b0\u5efa(N)", None))
        self.open.setText(QCoreApplication.translate("COORD", u"\u6253\u5f00(O)...", None))
        self.save.setText(QCoreApplication.translate("COORD", u"\u4fdd\u5b58(S)", None))
        self.save_as.setText(QCoreApplication.translate("COORD", u"\u53e6\u5b58\u4e3a(A)...", None))
        self.ellipsoid_management.setText(QCoreApplication.translate("COORD", u"\u692d\u7403\u7ba1\u7406(E)", None))
        self.quit.setText(QCoreApplication.translate("COORD", u"\u9000\u51fa(E)", None))
        self.map_projection.setText(QCoreApplication.translate("COORD", u"\u5730\u56fe\u6295\u5f71(T)...", None))
        self.ellipsoid_trans.setText(QCoreApplication.translate("COORD", u"\u692d\u7403\u8f6c\u6362(S)...", None))
        self.plane_trans.setText(QCoreApplication.translate("COORD", u"\u5e73\u9762\u8f6c\u6362(G)...", None))
        self.height_fit.setText(QCoreApplication.translate("COORD", u"\u9ad8\u7a0b\u62df\u5408(H)...", None))
        self.ITRF_frame.setText(QCoreApplication.translate("COORD", u"ITRF\u6846\u67b6(I)...", None))
        self.calculate4.setText(QCoreApplication.translate("COORD", u"\u8ba1\u7b97\u56db\u53c2\u6570(C)...", None))
        self.calculate3.setText(QCoreApplication.translate("COORD", u"\u8ba1\u7b97\u4e09\u53c2\u6570(Q)...", None))
        self.calculate7.setText(QCoreApplication.translate("COORD", u"\u8ba1\u7b97\u4e03\u53c2\u6570(K)...", None))
        self.tape_change.setText(QCoreApplication.translate("COORD", u"\u6362\u5e26\u8ba1\u7b97(P)...", None))
        self.concern.setText(QCoreApplication.translate("COORD", u"\u5173\u4e8e\u672c\u8f6f\u4ef6(A)", None))
        self.help.setText(QCoreApplication.translate("COORD", u"\u8054\u673a\u5e2e\u52a9(H)", None))
        self.workspaceTitle.setText(QCoreApplication.translate("COORD", u"CoordMaster \u00b7 \u5355\u70b9\u8f6c\u6362", None))
        self.batchNavigation.setText(QCoreApplication.translate("COORD", u"\u6279\u91cf\u8f6c\u6362", None))
        self.mapNavigation.setText(QCoreApplication.translate("COORD", u"\u5730\u56fe\u9884\u89c8", None))
        self.settingsNavigation.setText(QCoreApplication.translate("COORD", u"\u8bbe\u7f6e", None))
        self.helpNavigation.setText(QCoreApplication.translate("COORD", u"\u5e2e\u52a9", None))
        self.crsSectionTitle.setText(QCoreApplication.translate("COORD", u"\u5750\u6807\u53c2\u8003\u7cfb\u7edf (CRS)", None))
        self.sourceCrsLabel.setText(QCoreApplication.translate("COORD", u"\u6e90\u5750\u6807\u7cfb", None))
        self.sourceCrs.setText(QCoreApplication.translate("COORD", u"\u6e90\u5750\u6807\u7cfb \u00b7 EPSG:4326", None))
        self.swapCrs.setText(QCoreApplication.translate("COORD", u"\u21c4", None))
#if QT_CONFIG(accessibility)
        self.swapCrs.setAccessibleName(QCoreApplication.translate("COORD", u"\u4ea4\u6362\u5750\u6807\u7cfb", None))
#endif // QT_CONFIG(accessibility)
        self.targetCrsLabel.setText(QCoreApplication.translate("COORD", u"\u76ee\u6807\u5750\u6807\u7cfb", None))
        self.targetCrs.setText(QCoreApplication.translate("COORD", u"\u76ee\u6807\u5750\u6807\u7cfb \u00b7 EPSG:4978", None))
        self.choose_origin.setTitle(QCoreApplication.translate("COORD", u"\u9009\u62e9\u6e90\u5750\u6807\u7c7b\u578b", None))
        self.choose_origin_ECEF.setText(QCoreApplication.translate("COORD", u"\u7a7a\u95f4\u76f4\u89d2\u5750\u6807", None))
        self.GCS_1.setText(QCoreApplication.translate("COORD", u"\u5927\u5730\u5750\u6807", None))
        self.GCS_unit_1.setItemText(0, QCoreApplication.translate("COORD", u"\u5ea6:\u5206:\u79d2", None))
        self.GCS_unit_1.setItemText(1, QCoreApplication.translate("COORD", u"\u5ea6:\u5206", None))
        self.GCS_unit_1.setItemText(2, QCoreApplication.translate("COORD", u"\u5ea6", None))
        self.GCS_unit_1.setItemText(3, QCoreApplication.translate("COORD", u"\u79d2", None))
        self.GCS_unit_1.setItemText(4, QCoreApplication.translate("COORD", u"\u6beb\u79d2", None))
        self.GCS_unit_1.setItemText(5, QCoreApplication.translate("COORD", u"\u5ea6.\u5206\u79d2", None))
        self.GCS_unit_1.setItemText(6, QCoreApplication.translate("COORD", u"\u5ea6.\u5206", None))
        self.GCS_unit_1.setItemText(7, QCoreApplication.translate("COORD", u"\u5ea6\u00b0\u5206\u2032\u79d2\u2033", None))

        self.choose_origin_PCS.setText(QCoreApplication.translate("COORD", u"\u5e73\u9762\u5750\u6807", None))
        self.label.setText(QCoreApplication.translate("COORD", u"\u692d\u7403", None))
        self.comboBox_3.setItemText(0, QCoreApplication.translate("COORD", u"WGS84", None))
        self.comboBox_3.setItemText(1, QCoreApplication.translate("COORD", u"CGCS2000", None))
        self.comboBox_3.setItemText(2, QCoreApplication.translate("COORD", u"\u5317\u4eac54", None))
        self.comboBox_3.setItemText(3, QCoreApplication.translate("COORD", u"\u56fd\u5bb680", None))

        self.input_origin.setTitle(QCoreApplication.translate("COORD", u"\u8f93\u5165\u5750\u6807", None))
        self.label_3.setText(QCoreApplication.translate("COORD", u"X=", None))
        self.label_6.setText(QCoreApplication.translate("COORD", u"Y=", None))
        self.label_7.setText(QCoreApplication.translate("COORD", u"Z=", None))
        self.label_8.setText(QCoreApplication.translate("COORD", u"B=", None))
        self.lineEdit_6.setText(QCoreApplication.translate("COORD", u"00:00:00.000000N", None))
        self.label_9.setText(QCoreApplication.translate("COORD", u"L=", None))
        self.lineEdit_7.setText(QCoreApplication.translate("COORD", u"000:00:00.000000E", None))
        self.label_10.setText(QCoreApplication.translate("COORD", u"H=", None))
        self.lineEdit_8.setText(QCoreApplication.translate("COORD", u"0.0", None))
        self.label_4.setText(QCoreApplication.translate("COORD", u"\u6295\u5f71", None))
        self.comboBox_5.setItemText(0, QCoreApplication.translate("COORD", u"Gauss-Kr\u00fcger-3", None))
        self.comboBox_5.setItemText(1, QCoreApplication.translate("COORD", u"Gauss-Kr\u00fcger-6", None))
        self.comboBox_5.setItemText(2, QCoreApplication.translate("COORD", u"UTM", None))
        self.comboBox_5.setItemText(3, QCoreApplication.translate("COORD", u"EPSG 3857", None))

        self.label_11.setText(QCoreApplication.translate("COORD", u"x=", None))
        self.label_12.setText(QCoreApplication.translate("COORD", u"y=", None))
        self.choose_target.setTitle(QCoreApplication.translate("COORD", u"\u9009\u62e9\u76ee\u6807\u5750\u6807\u7c7b\u578b", None))
        self.choose_target_ECEF.setText(QCoreApplication.translate("COORD", u"\u7a7a\u95f4\u76f4\u89d2\u5750\u6807", None))
        self.GCS_2.setText(QCoreApplication.translate("COORD", u"\u5927\u5730\u5750\u6807", None))
        self.GCS_unit_2.setItemText(0, QCoreApplication.translate("COORD", u"\u5ea6:\u5206:\u79d2", None))
        self.GCS_unit_2.setItemText(1, QCoreApplication.translate("COORD", u"\u5ea6:\u5206", None))
        self.GCS_unit_2.setItemText(2, QCoreApplication.translate("COORD", u"\u5ea6", None))
        self.GCS_unit_2.setItemText(3, QCoreApplication.translate("COORD", u"\u79d2", None))
        self.GCS_unit_2.setItemText(4, QCoreApplication.translate("COORD", u"\u6beb\u79d2", None))
        self.GCS_unit_2.setItemText(5, QCoreApplication.translate("COORD", u"\u5ea6.\u5206\u79d2", None))
        self.GCS_unit_2.setItemText(6, QCoreApplication.translate("COORD", u"\u5ea6.\u5206", None))
        self.GCS_unit_2.setItemText(7, QCoreApplication.translate("COORD", u"\u5ea6\u00b0\u5206\u2032\u79d2\u2033", None))

        self.choose_target_PCS.setText(QCoreApplication.translate("COORD", u"\u5e73\u9762\u5750\u6807", None))
        self.label_2.setText(QCoreApplication.translate("COORD", u"\u692d\u7403", None))
        self.comboBox_4.setItemText(0, QCoreApplication.translate("COORD", u"WGS84", None))
        self.comboBox_4.setItemText(1, QCoreApplication.translate("COORD", u"CGCS2000", None))
        self.comboBox_4.setItemText(2, QCoreApplication.translate("COORD", u"\u5317\u4eac54", None))
        self.comboBox_4.setItemText(3, QCoreApplication.translate("COORD", u"\u56fd\u5bb680", None))

        self.output_target.setTitle(QCoreApplication.translate("COORD", u"\u8f6c\u6362\u7ed3\u679c", None))
        self.label_14.setText(QCoreApplication.translate("COORD", u"X=", None))
        self.label_15.setText(QCoreApplication.translate("COORD", u"Y=", None))
        self.label_16.setText(QCoreApplication.translate("COORD", u"Z=", None))
        self.label_17.setText(QCoreApplication.translate("COORD", u"B=", None))
        self.label_18.setText(QCoreApplication.translate("COORD", u"L=", None))
        self.label_19.setText(QCoreApplication.translate("COORD", u"H=", None))
        self.lineEdit_17.setText("")
        self.label_5.setText(QCoreApplication.translate("COORD", u"\u6295\u5f71", None))
        self.comboBox_6.setItemText(0, QCoreApplication.translate("COORD", u"Gauss-Kr\u00fcger-3", None))
        self.comboBox_6.setItemText(1, QCoreApplication.translate("COORD", u"Gauss-Kr\u00fcger-6", None))
        self.comboBox_6.setItemText(2, QCoreApplication.translate("COORD", u"UTM", None))
        self.comboBox_6.setItemText(3, QCoreApplication.translate("COORD", u"EPSG 3857", None))

        self.label_20.setText(QCoreApplication.translate("COORD", u"x=", None))
        self.label_21.setText(QCoreApplication.translate("COORD", u"y=", None))
        self.projectedHeightLabel.setText(QCoreApplication.translate("COORD", u"h (m)", None))
        self.pushButton.setText(QCoreApplication.translate("COORD", u"\u8f6c\u6362\u5750\u6807", None))
        self.copyResult.setText(QCoreApplication.translate("COORD", u"\u590d\u5236\u7ed3\u679c", None))
        self.detailsToggle.setText(QCoreApplication.translate("COORD", u"\u8f6c\u6362\u4fe1\u606f", None))
        self.operationStatus.setText(QCoreApplication.translate("COORD", u"\u9009\u62e9\u5750\u6807\u7cfb\u540e\u8f93\u5165\u5750\u6807\u3002\u9ad8\u5ea6\u4e0d\u5f97\u7528\u96f6\u4ee3\u66ff\u672a\u77e5\u503c\u3002", None))
        self.coordinate_conversion.setTitle(QCoreApplication.translate("COORD", u"\u5750\u6807\u8f6c\u6362", None))
        self.sevenTrans.setText(QCoreApplication.translate("COORD", u"\u4e03\u53c2\u6570\u8f6c\u6362", None))
        self.planeTrans.setText(QCoreApplication.translate("COORD", u"\u5e73\u9762\u8f6c\u6362", None))
        self.heightFit.setText(QCoreApplication.translate("COORD", u"\u9ad8\u7a0b\u62df\u5408", None))
        self.menu.setTitle(QCoreApplication.translate("COORD", u"\u6587\u4ef6(F)", None))
        self.menu_2.setTitle(QCoreApplication.translate("COORD", u"\u8bbe\u7f6e(P)", None))
        self.menu_3.setTitle(QCoreApplication.translate("COORD", u"\u5e2e\u52a9(A)", None))
    # retranslateUi

