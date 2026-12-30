import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:test/test.dart';

void main() {
  test('permission test', () {
    DeltaTraceDatabase db = DeltaTraceDatabase();
    Query q = QueryBuilder.clear(
      target: "user",
      mustAffectAtLeastOne: false,
    ).build();
    TransactionQuery tq = TransactionQuery(queries: [q]);
    final r1 = db.executeQuery(q, collectionPermissions: null);
    final r2 = db.executeQuery(q, collectionPermissions: {});
    final r3 = db.executeQuery(
      q,
      collectionPermissions: {"user": Permission([])},
    );
    final r4 = db.executeQuery(
      q,
      collectionPermissions: {
        "user": Permission([EnumQueryType.add]),
      },
    );
    final r5 = db.executeQuery(
      q,
      collectionPermissions: {
        "user": Permission([EnumQueryType.clear]),
      },
    );
    final r6 = db.executeQuery(
      q,
      collectionPermissions: {
        "item": Permission([EnumQueryType.clear]),
      },
    );
    final tr1 = db.executeTransactionQuery(tq, collectionPermissions: null);
    final tr2 = db.executeTransactionQuery(tq, collectionPermissions: {});
    final tr3 = db.executeTransactionQuery(
      tq,
      collectionPermissions: {"user": Permission([])},
    );
    final tr4 = db.executeTransactionQuery(
      tq,
      collectionPermissions: {
        "user": Permission([EnumQueryType.add]),
      },
    );
    final tr5 = db.executeTransactionQuery(
      tq,
      collectionPermissions: {
        "user": Permission([EnumQueryType.clear]),
      },
    );
    final tr6 = db.executeTransactionQuery(
      tq,
      collectionPermissions: {
        "item": Permission([EnumQueryType.clear]),
      },
    );
    expect(r1.isSuccess, true);
    expect(r2.isSuccess, false);
    expect(r3.isSuccess, false);
    expect(r4.isSuccess, false);
    expect(r5.isSuccess, true);
    expect(r6.isSuccess, false);
    expect(tr1.isSuccess, true);
    expect(tr2.isSuccess, false);
    expect(tr3.isSuccess, false);
    expect(tr4.isSuccess, false);
    expect(tr5.isSuccess, true);
    expect(tr6.isSuccess, false);
  });

  test("denyRegex", () {
    final db = DeltaTraceDatabase();
    final regex = FieldMatchesRegex("a", "x");
    final plain = FieldEquals("a", "x");
    final deny = Permission([EnumQueryType.search], denyRegex: true);
    final allow = Permission([EnumQueryType.search]);

    bool ok(QueryNode node, Permission p) {
      final q = QueryBuilder.search(target: "user", queryNode: node).build();
      final results = {
        for (final i in [
          q,
          q.toDict(),
          TransactionQuery(queries: [q]),
          DryRunQuery(q),
        ])
          db
              .executeQueryObject(i, collectionPermissions: {"user": p})
              .isSuccess,
      };
      return results.single;
    }

    for (final node in [
      regex,
      AndNode([plain, regex]),
      OrNode([plain, NotNode(regex)]),
    ]) {
      expect(ok(node, deny), false);
      expect(ok(node, Permission.fromDict(deny.toDict())), false);
      expect(ok(node, allow), true);
    }
    expect(ok(AndNode([plain, NotNode(plain)]), deny), true);
    expect(deny == allow, false);
    // 以前の版で保存したもの。
    final old = Permission.fromDict({
      "allows": ["search"],
    });
    expect(old.denyRegex, false);
  });
}
