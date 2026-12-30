# coding: utf-8
from enum import Enum

class EnumQueryType(Enum):
    """
    (en) An enum that defines the type of query.

    (ja) クエリの種類を定義したEnum。
    """
    add = "add"
    update = "update"
    updateOne = "updateOne"
    delete = "delete"
    deleteOne = "deleteOne"
    search = "search"
    searchOne = "searchOne"
    getAll = "getAll"
    conformToTemplate = "conformToTemplate"  # DB shape change.
    renameField = "renameField"  # DB field name change.
    count = "count"  # get all items count.
    clear = "clear"  # delete all items.
    clearAdd = "clearAdd"  # clear then add.
    removeCollection = "removeCollection" # A special query that is not allowed in a transaction.
    merge = "merge"
    aggregate = "aggregate"  # read only, calculates aggregations.
    addCsv = "addCsv"  # add items converted from CSV text.
    clearAddCsv = "clearAddCsv"  # clear then add items converted from CSV text.
    copyCollection = "copyCollection"  # copy a collection under a new name. Not allowed in a transaction.
    mask = "mask"  # overwrite the values of the specified fields in all items.
    getKeys = "getKeys"  # read only, get the field names used in all items.
    getSchema = "getSchema"  # read only, get the overview of a collection, or of all collections with "*".
    patch = "patch"  # change parts of the items (see FieldUpdate).
    patchOne = "patchOne"  # patch only the first item.
    upsert = "upsert"  # overwrite the items that have the same keys, and add the others.
    searchText = "searchText"  # search by words, and return the closest items first.
