Écarts livraison / facturation
==============================

`English version <README.rst>`_

Pour préparer l’arrêté comptable, contrôlez les écarts entre les quantités
livrées et facturées sur les commandes de vente.

Ce module ajoute le tableau de bord **Écarts livraison / facturation** dans les
rapports du menu **Ventes**. Il affiche les lignes de commande de vente et permet
de forcer l’état des commandes confirmées après vérification de l’écart.

* **Forcer la réception** s’applique aux lignes dont la quantité facturée est
  supérieure à la quantité livrée.
* **Forcer la facturation** s’applique aux lignes dont la quantité livrée est
  supérieure à la quantité facturée.

La sélection de plusieurs lignes permet de solder en une seule opération
l’état de livraison ou de facturation de plusieurs commandes de vente. Le
module s’appuie sur les modules OCA ``sale_delivery_state`` pour les commandes
facturées mais non livrées et ``sale_force_invoiced`` pour les commandes livrées
mais non facturées.
