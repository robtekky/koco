# Calibre KOReader Collections

**Calibre plugin for synchronizing KOReader collections with a Calibre custom column.**

> **Status: Beta**
>
> The plugin is functional and tested, but the project is still under active development. Back up your Calibre library before using it.

## Requirements

* **Calibre** with support for the KOReader collection synchronization protocol.

  * The required `GET_COLLECTIONS` and `UPDATE_COLLECTIONS` opcodes have been merged upstream into Calibre's `master` branch.
  * A stable Calibre release containing those changes may still be pending.
* **KOReader** with support for the same collection synchronization protocol.

  * The KOReader-side implementation is currently under upstream review and may not yet be included in an official stable release.
* The KOReader device must be connected to Calibre using Calibre's normal **wireless device connection mechanism**.
* The KOReader side of the protocol is implemented in `calibre.koplugin`. No separate KOReader plugin is required.

## Tested environment

The plugin has been developed and tested primarily in:

* Calibre 9.14
* Kindle 6th generation running KOReader
* Linux development environment

The plugin itself runs inside Calibre and is intended to work on the platforms supported by Calibre.

## Architecture

The synchronization model is intentionally simple:

* **Base state** represents the last known state of KOReader used as the reference for synchronization.
* **Desired state** is the current collection state represented by Calibre and is authoritative when updating KOReader.
* **Pending changes** are the Calibre changes made since the current base was established.
* A new `GET_COLLECTIONS` replaces the old base with the newly retrieved KOReader state and reapplies any pending Calibre changes on top of it.
* `UPDATE_COLLECTIONS` makes KOReader match the desired Calibre state.


```mermaid
flowchart LR
    K["KOReader<br/><br/>Current collection state"]

    subgraph C["Calibre + Calibre KOReader Collections"]
        B["BASE STATE<br/><br/>Last known KOReader state"]
        P["PENDING CALIBRE CHANGES<br/><br/>Changes made since the previous base"]
        D["DESIRED STATE<br/><br/>Authoritative target for UPDATE"]
    end

    K -->|"GET_COLLECTIONS"| B
    B -->|"new base + pending changes"| D
    P -->|"reapply pending changes"| D
    D -->|"UPDATE_COLLECTIONS"| K

    K -.->|"Force GET<br/>replace old base"| B
```

The important distinction is that a new GET does **not** simply overwrite Calibre with whatever is currently on KOReader. If the user has already made changes in Calibre since the previous base, those changes are preserved and reapplied to the newly retrieved KOReader state.

## What the plugin does

The plugin synchronizes only the following aspects of KOReader collections:

* Collection names and existence
* Book membership in collections

It does **not** synchronize or modify collection metadata such as:

* `order`
* `coll_settings`
* Other KOReader-specific collection metadata

The synchronization is therefore deliberately limited to the logical relationship:

```text
collection <-> books
```

KOReader remains responsible for its own collection metadata.

## First connection

When the KOReader device is connected for the first time, the plugin performs a `GET_COLLECTIONS`.

This retrieves the complete current collection state from KOReader and establishes the initial Calibre base state.

The initial synchronization therefore starts conceptually as:

```text
Before first GET:

KOReader:       { current collections }
Calibre base:   {}
Calibre desired:{}

After first GET:

KOReader:       { current collections }
Calibre base:   { current collections }
Calibre desired:{ current collections }
```

The initial GET **does not modify KOReader**.

It modifies the Calibre-side representation so that it starts from the state actually found on the device.

Empty KOReader collections are included.

From that point onward, the normal workflow is:

1. Retrieve the current KOReader state with `GET_COLLECTIONS`.
2. Make collection changes in Calibre's Grid/custom column.
3. Apply those changes to Calibre.
4. Send an explicit `UPDATE_COLLECTIONS` when the user wants to modify KOReader.

## Installation and first use

### 1. Install the Calibre plugin

Install the plugin through Calibre's normal plugin installation mechanism.

### 2. Configure the plugin

Configure:

* The custom column heading used to store KOReader collections.
* Collections that should be excluded from synchronization.

The default custom column heading is:

```text
KOReader Collections
```

with the internal label:

```text
#koreader_collections
```

### 3. Connect KOReader to Calibre

Connect the device to Calibre using Calibre's normal wireless device connection mechanism.

Once the device is recognized, the plugin performs an initial `GET_COLLECTIONS`.

The retrieved state becomes the new base state in Calibre.

No `UPDATE_COLLECTIONS` is performed merely by connecting the device.

If the configured custom column does not exist, the plugin creates it and asks Calibre to be restarted before continuing.

If a column with the configured name already exists but cannot be identified as the plugin's own column, the plugin does not take ownership of it and initialization cannot continue.

### 4. Review the imported collections

The collections returned by KOReader are imported into the Calibre representation.

Empty collections are preserved as collection names even though a Calibre custom column cannot represent an empty collection directly.

### 5. Edit collections in the Grid

Use the plugin's collection Grid to:

* Add a book to a collection
* Remove a book from a collection
* Create a collection
* Remove a collection

The Grid also provides filters for selecting which collections and books are displayed.

These changes modify the **desired Calibre state**.

They do not modify KOReader.

Click **Apply** to save the changes to Calibre.

### 6. Update KOReader

When the desired Calibre state is ready, use **Update KOReader**.

The plugin compares the desired Calibre state with the current base state and generates the required collection changes.

It then sends `UPDATE_COLLECTIONS` to KOReader.

After a successful update, KOReader matches the desired Calibre state.

Because the update is successful, the plugin also knows that this resulting state is now the current KOReader state for the active synchronization session.

## Normal workflow

The intended workflow is:

```text
Connect KOReader
       │
       ▼
 GET_COLLECTIONS
       │
       ▼
 Establish / refresh base state
       │
       ▼
 Edit collections in Calibre
       │
       ▼
      Apply
       │
       ▼
 Desired Calibre state
       │
       ▼
 Update KOReader
       │
       ▼
 UPDATE_COLLECTIONS
       │
       ▼
 KOReader matches desired state
```

If KOReader may have been modified directly since the last GET, use **Force GET** before updating it. `UPDATE_COLLECTIONS` does not implicitly retrieve a fresh KOReader state first.

## Actions

| Action                   |                               Calibre |     KOReader |
| ------------------------ | ------------------------------------: | -----------: |
| Initial connection / GET |              Changes collection state | Not modified |
| **Force GET**            | Changes base/desired collection state | Not modified |
| **Apply**                |                   Saves desired state | Not modified |
| **Update KOReader**      |                          Not modified |      Updated |

The important distinction is that **GET is read-only with respect to KOReader**, while **UPDATE is write-only with respect to KOReader**.

## GET_COLLECTIONS

`GET_COLLECTIONS` retrieves the complete current collection state from KOReader.

The response contains:

```text
collection name -> book paths
```

Book paths are relative to the KOReader home directory.

Empty collections are included.

Collection metadata is not returned because metadata is outside the scope of this synchronization protocol.

### GET and the base state

Every successful `GET_COLLECTIONS` establishes a new base state.

The previous base is no longer used as the current KOReader base.

If there are no pending Calibre changes, the newly retrieved KOReader state simply becomes the new desired state as well.

If there are pending Calibre changes, those changes are calculated relative to the previous base and reapplied to the new KOReader state.

### Force GET

**Force GET** is useful when KOReader may have changed independently of Calibre.

For example, suppose the current state is:

```text
KOReader / base:
    fiction   -> A, B
    history   -> C

Calibre desired:
    fiction   -> A
    history   -> C
    new_collection -> D
```

The pending Calibre changes are:

```text
fiction:
    remove B

new_collection:
    create collection
    add D
```

Now suppose the user creates a new collection directly in KOReader:

```text
KOReader:
    fiction           -> A, B
    history           -> C
    kindle_collection -> E
```

A Force GET retrieves that complete state and replaces the old base.

The plugin then reapplies the pending Calibre changes:

```text
New desired state:

fiction:
    A

history:
    C

kindle_collection:
    E

new_collection:
    D
```

The important point is that `kindle_collection`, which was created directly in KOReader, is preserved because it was part of the newly retrieved base.

At the same time, the pending Calibre changes are not lost.

The resulting desired state is stored in Calibre. It is **not** sent to KOReader by the Force GET itself.

A later **Update KOReader** is required to apply that desired state to the device.

## UPDATE_COLLECTIONS

`UPDATE_COLLECTIONS` uses the desired Calibre state as its authoritative target.

The operation:

* Creates Calibre collections that do not exist in KOReader.
* Creates empty collections when required.
* Adds missing book memberships.
* Removes unwanted book memberships.
* Removes KOReader collections that are absent from the desired Calibre state.
* Removes empty KOReader collections when they are absent from the desired Calibre state.
* Preserves collection metadata.
* Leaves excluded collections completely untouched.

The plugin does not modify Calibre as part of `UPDATE_COLLECTIONS`.

### KOReader-only collections

A collection existing only in KOReader is not automatically considered protected.

If it is not present in the desired Calibre state, it is removed during `UPDATE_COLLECTIONS`.

This also applies to collections created manually in KOReader.

If a manually created collection should be retained, it must therefore be represented in the desired Calibre state or excluded from synchronization.

### Empty collections

Empty collections are fully supported.

For example, a Calibre collection with no books can still result in an empty KOReader collection being created.

Likewise, an empty KOReader collection that is no longer present in the desired Calibre state can be removed.

## Force GET versus Update KOReader

These two operations intentionally have opposite roles.

### Force GET

```text
KOReader
   │
   │ complete current state
   ▼
Calibre base
   │
   │ reapply pending Calibre changes
   ▼
Calibre desired
```

It is useful when KOReader may have changed independently.

It never writes to KOReader.

### Update KOReader

```text
Calibre desired
   │
   │ calculate differences
   ▼
UPDATE_COLLECTIONS
   │
   ▼
KOReader
```

It makes KOReader match Calibre.

It does not perform an implicit GET first.

If the user wants changes made directly in KOReader to be incorporated before an update, **Force GET should be used first**.

## No persistent collection snapshot

The plugin does not maintain a persistent historical snapshot of KOReader collections.

It does not keep:

* A permanent list of collections created by the plugin
* A historical collection database
* A persistent "managed collections" snapshot
* A separate persistent KOReader collection authority

The model is instead:

```text
GET_COLLECTIONS
      │
      ▼
 current KOReader state
      │
      ▼
     BASE
      │
      │ + pending Calibre changes
      ▼
   DESIRED
      │
      ▼
UPDATE_COLLECTIONS
      │
      ▼
   KOReader
```

The base is a synchronization reference for the current state of the plugin, not a permanent historical record.

## Calibre custom column

The plugin uses a Calibre custom column to represent collection membership.

Default configuration:

```text
Display name: KOReader Collections
Internal label: #koreader_collections
```

The custom column contains the collection names associated with each Calibre book.

### Empty collections

Because a Calibre custom column is attached to books, it cannot by itself represent a collection containing zero books.

Empty collection names are therefore stored separately by the plugin.

This allows the plugin to distinguish:

```text
collection does not exist
```

from:

```text
collection exists but currently contains no books
```

### Existing custom columns

If the configured column does not exist, the plugin creates it.

If a column with the configured name already exists but cannot be identified as belonging to this plugin, the plugin does not take it over.

This prevents accidental modification of an unrelated Calibre custom column.

## Collection Grid

The collection Grid provides a book-oriented view of the desired collection state.

Rows represent Calibre books.

Columns represent collections.

The Grid can be used to:

* Add or remove book membership
* Create collections
* Remove collections
* Filter the displayed books
* Filter the displayed collections

Changes made in the Grid update the desired Calibre state.

They are not sent to KOReader until **Update KOReader** is explicitly requested.

Clicking **Apply** only saves the changes to Calibre.

## Excluding collections

Collections can be excluded from synchronization.

Excluded collections are treated as completely outside the synchronization contract.

The plugin does not:

* Create them
* Remove them
* Add memberships
* Remove memberships
* Calculate membership differences for them

When a new KOReader state is retrieved, excluded collections are preserved independently of the Calibre desired state.

This allows KOReader-only collections to coexist with the collections managed by Calibre.

## Book resolution

The synchronization operates on books that can be resolved between Calibre and the connected KOReader device.

### Calibre books not found on KOReader

A Calibre book that cannot be resolved to a book on the connected device cannot contribute a device-side membership.

It is therefore ignored when constructing the KOReader update.

This does not remove the book or its Calibre collection membership from Calibre.

### KOReader books not found in Calibre

A KOReader book that cannot be resolved to a Calibre book is not imported as a Calibre book membership.

It therefore cannot be represented as a Calibre collection membership.

During a later `UPDATE_COLLECTIONS`, collection membership is still determined by the desired Calibre state; an unresolved KOReader book is not treated as a special protected membership.

## Synchronization rules

The following rules define the synchronization contract.

1. `GET_COLLECTIONS` retrieves the complete current KOReader collection state.
2. Empty KOReader collections are included.
3. A successful GET establishes a new KOReader base state.
4. The previous base is discarded as the current synchronization reference.
5. Direct KOReader changes that are present in the new GET therefore become part of the new base.
6. Pending Calibre changes made since the previous base are reapplied to the new base.
7. The resulting state becomes the new desired Calibre state.
8. A GET never modifies KOReader.
9. The Grid represents the desired Calibre state.
10. **Apply** saves desired collection changes to Calibre only.
11. `UPDATE_COLLECTIONS` uses the desired Calibre state as its authoritative target.
12. Collections present in Calibre but absent from KOReader are created.
13. Calibre-only empty collections are created.
14. Collections present in KOReader but absent from desired Calibre state are removed.
15. Empty KOReader-only collections are also removed.
16. Manually created KOReader collections receive no special preservation treatment unless they are excluded or represented in the desired Calibre state.
17. Collection metadata is never modified by synchronization.
18. Collection order is never modified by synchronization.
19. Other KOReader collection settings such as `coll_settings` are never modified.
20. Excluded collections are completely outside the synchronization process.
21. Calibre books that cannot be resolved to the connected device are ignored when constructing device-side membership changes.
22. KOReader books that cannot be resolved to Calibre are not imported into Calibre.
23. Connecting the device performs a GET/base refresh, not an UPDATE.
24. Force GET performs the same kind of complete retrieval explicitly requested by the user.
25. `UPDATE_COLLECTIONS` does not implicitly perform a GET.
26. If KOReader may have changed directly since the last GET, Force GET should be used before updating if those changes should be incorporated.
27. If the desired state already matches the known KOReader state, no collection update is required.
28. After a successful UPDATE, the resulting desired state is known to match KOReader and can be used as the current synchronization base for the active session.

## Protocol

The collection synchronization protocol adds two operations to the Calibre/KOReader wireless connection.

| Operation            | Opcode | Direction          | Purpose                                                  |
| -------------------- | -----: | ------------------ | -------------------------------------------------------- |
| `GET_COLLECTIONS`    |   `21` | KOReader → Calibre | Retrieve the complete current KOReader collection state  |
| `UPDATE_COLLECTIONS` |   `22` | Calibre → KOReader | Make KOReader match the desired Calibre collection state |

The opcodes are registered in Calibre's Smart Device App driver and implemented by KOReader's `calibre.koplugin`.

### GET_COLLECTIONS response

The response represents collections as:

```text
collection name -> collection book paths
```

Book paths are relative to the KOReader home directory.

Files outside the KOReader home directory are ignored.

Collection metadata is not transmitted.

### UPDATE_COLLECTIONS payload

The update payload can contain:

```text
add
remove
add_collections
remove_collections
```

Conceptually:

```text
add:
    collection -> books to add

remove:
    collection -> books to remove

add_collections:
    collections to create

remove_collections:
    collections to remove
```

Collections are removed before additions and membership changes are applied.

Collection creation supports empty collections.

Only valid KOReader book paths are accepted for membership changes.

Existing collection metadata is preserved.

## Development

The plugin is developed as a normal Calibre plugin and can be tested independently from the KOReader device.

Run the test suite with:

```bash
python -m unittest discover -s . -p 'test_*.py'
```

Run the static checks with:

```bash
ruff check .
ruff format --check .
pyright
```

The project should pass all of the above checks before submitting changes.

## Test coverage

The test suite covers the collection synchronization contract, including:

* Collection retrieval
* Empty collections
* Collections containing books
* Ignoring files outside the KOReader home directory
* Collection creation
* Collection removal
* Empty collection creation
* Membership additions
* Membership removals
* Removal before additions
* No-op updates
* Collection metadata preservation
* Unrelated collections
* Invalid update payloads
* Invalid collection paths
* Nonexistent files
* Calibre/KOReader book resolution
* Base-state rebasing
* Pending Calibre changes across a new GET
* Excluded collections

## Development environment

The plugin is developed in a POSIX-like environment such as Linux, macOS, or WSL.

It runs inside Calibre and uses Calibre's existing device infrastructure for communication with KOReader.

No additional KOReader-side plugin is required beyond the collection synchronization support implemented in `calibre.koplugin`.

## Contributing

Contributions, bug reports, test results, and improvements are welcome.

When reporting synchronization problems, please include:

* Calibre version
* KOReader version/build
* Device model
* Whether the problem occurred during GET, Force GET, Apply, or Update
* The relevant collection configuration
* Whether collections had been modified directly in KOReader
* Relevant Calibre/plugin logs when available

Please avoid sharing your Calibre library or personal book metadata unless it is necessary to reproduce the problem.

## License

See the repository license for the terms applicable to this project.
