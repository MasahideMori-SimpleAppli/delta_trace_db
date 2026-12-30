/// (en) An enum that defines the type of query.
///
/// (ja) クエリの種類を定義したEnum。
enum EnumQueryType {
  add,
  update,
  updateOne,
  delete,
  deleteOne,
  search,
  searchOne,
  getAll,
  conformToTemplate, // DB shape change.
  renameField, // DB field name change.
  count, // get all items count.
  clear, // delete all items.
  clearAdd, // clear then add.
  removeCollection, // A special query that is not allowed in a transaction.
  merge,
  aggregate, // read only, calculates aggregations.
  addCsv, // add items converted from CSV text.
  clearAddCsv, // clear then add items converted from CSV text.
  copyCollection, // copy a collection under a new name. Not allowed in a transaction.
  mask, // overwrite the values of the specified fields in all items.
  getKeys, // read only, get the field names used in all items.
  getSchema, // read only, get the overview of a collection, or of all collections with "*".
  patch, // change parts of the items (see FieldUpdate).
  patchOne, // patch only the first item.
  upsert, // overwrite the items that have the same keys, and add the others.
  searchText, // search by words, and return the closest items first.
}
