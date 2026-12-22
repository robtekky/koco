![Calibre KOReader Collections](images/icon.png)

# KoCo

**Calibre KOReader Collections**

**Synchronize your KOReader collections with Calibre.**

Manage your KOReader collections from Calibre's book grid, while preserving KOReader's own collection metadata and unmanaged books.

## Support

KoCo is free and open-source software. If you find it useful, you can support its development and maintenance through Liberapay.

[Support KoCo](https://liberapay.com/koco-calibre/)


```text

                         Calibre KOReader Collections
                                  │
                    ┌─────────────┴─────────────┐
                    │                           │
                    │        COLLECTIONS        │
                    │                           │
                    └─────────────┬─────────────┘
                                  │
             ┌────────────────────┴────────────────────┐
             │                                         │
             ▼                                         ▼
      ┌───────────────┐                         ┌───────────────┐
      │    KOReader   │                         │    Calibre    │
      │               │                         │               │
      │ collections   │                         │ custom column │
      │ books         │                         │ collection    │
      │ metadata      │                         │ grid          │
      └───────┬───────┘                         └───────┬───────┘
              │                                         │
              │          GET_COLLECTIONS                │
              ├────────────────────────────────────────►│
              │                                         │
              │          UPDATE_COLLECTIONS             │
              │◄────────────────────────────────────────┤
              │                                         │
              ▼                                         ▼
       Current device                           Desired Calibre
           state                                      state

       ┌────────────────────────────────────────────────────────┐
       │                    WHAT IS SYNCED                      │
       │                                                        │
       │  Collection names            ✓                         │
       │  Managed book membership     ✓                         │
       │  Empty collections           ✓                         │
       │                                                        │
       │  Unmanaged books         preserved                     │
       │  Collection metadata     unchanged                     │
       │  Collection order        unchanged                     │
       └────────────────────────────────────────────────────────┘
```

**In short:**

* **GET** the current collections from KOReader.
* **Edit** collection membership in Calibre.
* **UPDATE** KOReader when you are ready.
* **Preserve** unmanaged books and KOReader collection metadata.
* **Create and manage** empty collections.
* **Exclude** collections that should remain outside synchronization.

> **Status: Beta**
>
> The plugin is functional and tested, but the project is still under active development. Back up your Calibre library before using it.

## Requirements

KoCo requires:

- **calibre v9.15 or newer**, with support for the KOReader collection synchronization protocol.
- **KOReader [minimum version TBD] or newer**, with support for the KOReader  collection synchronization protocol.
- A wireless connection between calibre and KOReader.

KOReader support is currently under upstream review and has not yet been merged.

Older versions of calibre or KOReader do not support the protocol required by KoCo.

## Tested environment

The plugin has been developed and tested primarily with:

* Calibre 9.15
* Kindle 6th generation running KOReader
* Linux development environment

The plugin itself runs inside Calibre and is intended to work on the platforms supported by Calibre.

## What this plugin does

The plugin provides a Calibre-side interface for managing KOReader collections.

It stores collection membership in a Calibre custom column and synchronizes that membership with KOReader when explicitly requested.

In the collection grid, clicking a collection header selects that collection and moves its books to the top of the grid. Clicking the header again clears the selection and restores the original book order. The selected collection can also be removed explicitly with **Remove collection**.

The synchronization covers:

* Collection names and existence
* Book membership in collections
* Empty collections

It deliberately does **not** synchronize:

* Collection order
* `coll_settings`
* Other KOReader-specific collection metadata

The basic model is:

```text
collection <-> books
```

KOReader remains responsible for its own collection metadata.

## Managed and unmanaged books

A central part of the synchronization model is the distinction between **managed** and **unmanaged** books.

### Managed books

A book is considered managed when it can be resolved between Calibre and the connected KOReader device.

Managed books are the only books whose collection memberships the plugin may add or remove during synchronization.

Books sent from Calibre to KOReader are stored in KOReader's configured `inbox_dir`.

### Unmanaged books

A book is unmanaged when it exists on KOReader but cannot be resolved to a Calibre book for the current device connection.

Unmanaged books may be stored anywhere on the KOReader filesystem.

The plugin does **not** remove unmanaged book memberships.

This allows KOReader collections to contain books that are outside the Calibre-managed set.

For example:

```text
fiction:
    managed-A
    managed-B
    unmanaged-C
```

If `fiction` is removed from the desired Calibre state, the plugin removes the memberships of `managed-A` and `managed-B`, but preserves `unmanaged-C`.

The collection therefore remains in KOReader:

```text
fiction:
    unmanaged-C
```

If the collection contains only managed books, it can be removed completely.

If it contains only unmanaged books, it is left untouched.

## Synchronization model

The plugin uses three logical states:

* **Base** — the last complete KOReader state retrieved by `GET_COLLECTIONS`.
* **Desired** — the current collection state represented by Calibre.
* **Pending changes** — changes made in Calibre since the current base was established.

```mermaid
flowchart LR
    K["KOReader<br/>current state"]

    subgraph C["Calibre"]
        B["BASE<br/>last retrieved KOReader state"]
        P["PENDING CHANGES<br/>edits made in Calibre"]
        D["DESIRED<br/>state to apply"]
    end

    K -->|"GET_COLLECTIONS"| B
    B --> D
    P --> D
    D -->|"UPDATE_COLLECTIONS"| K

    K -.->|"Force GET"| B
```

A new `GET_COLLECTIONS` does **not** simply overwrite Calibre with the newly retrieved state.

Instead:

1. The newly retrieved KOReader state becomes the new base.
2. Changes made in Calibre since the previous base are identified.
3. Those pending Calibre changes are reapplied to the new base.
4. The resulting state becomes the new desired Calibre state.

This allows changes made directly in KOReader to be incorporated without losing pending Calibre edits.

## First connection

When the KOReader device is connected, the plugin performs a `GET_COLLECTIONS`.

The first GET establishes the initial base state.

Conceptually:

```text
Before first GET:

KOReader:        current collections
Calibre base:    empty
Calibre desired: empty


After first GET:

KOReader:        current collections
Calibre base:    retrieved state
Calibre desired: retrieved state
```

The initial GET does **not** modify KOReader.

It only establishes the Calibre-side representation from the state currently found on the device.

Empty KOReader collections are included.

Books that cannot be resolved to Calibre are not imported as Calibre memberships.

## Installation and first use

### 1. Install the plugin

Install the plugin through Calibre's normal plugin installation mechanism.

### 2. Configure the plugin

Configure:

* The custom column heading used for KOReader collections.
* Collections that should be excluded from synchronization.

The default custom column is:

```text
Display name: KOReader Collections
Internal label: #koreader_collections
```

### 3. Connect KOReader

Connect the KOReader device using Calibre's normal wireless device connection mechanism.

Once the device is recognized, the plugin performs `GET_COLLECTIONS`.

No `UPDATE_COLLECTIONS` is performed merely by connecting the device.

If the configured custom column does not exist, the plugin creates it and asks Calibre to restart before continuing.

If a column with the configured name already exists but cannot be identified as belonging to this plugin, the plugin does not take ownership of it.

### 4. Review the retrieved collections

The collections returned by KOReader become the new synchronization base.

Resolvable books are represented in Calibre.

Empty collections are preserved separately because a Calibre custom column cannot represent a collection with zero books.

Unresolvable KOReader books are treated as unmanaged and are not imported as Calibre memberships.

### 5. Edit collections in the Grid

The collection Grid can be used to:

* Add a book to a collection
* Remove a book from a collection
* Create a collection
* Remove a collection
* Filter books
* Filter collections

Grid changes modify the desired Calibre state.

They do not modify KOReader.

Click **Apply** to save the changes to Calibre.

### 6. Update KOReader

When the desired state is ready, use **Update KOReader**.

The plugin compares the desired state with the current base and generates the required update.

It then sends `UPDATE_COLLECTIONS` to KOReader.

Only collection memberships controlled by the synchronization are changed.

Unmanaged memberships are preserved.

## Normal workflow

```text
Connect KOReader
       │
       ▼
 GET_COLLECTIONS
       │
       ▼
 Establish / refresh BASE
       │
       ▼
 Edit collections in Calibre
       │
       ▼
      Apply
       │
       ▼
 DESIRED CALIBRE STATE
       │
       ▼
 Update KOReader
       │
       ▼
 UPDATE_COLLECTIONS
       │
       ▼
 KOReader updated
```

If KOReader may have been modified directly since the last GET, use **Force GET** before updating if those changes should be incorporated.

`UPDATE_COLLECTIONS` does not implicitly perform a GET.

## Actions

| Action                   | Calibre                                      | KOReader     |
| ------------------------ | -------------------------------------------- | ------------ |
| Initial connection / GET | Refreshes collection state                   | Not modified |
| **Force GET**            | Replaces base and recalculates desired state | Not modified |
| **Apply**                | Saves desired state                          | Not modified |
| **Update KOReader**      | Sends the required update                    | Modified     |

The important distinction is:

* **GET is read-only with respect to KOReader.**
* **UPDATE is the operation that modifies KOReader.**
* **Apply only modifies Calibre.**

## GET_COLLECTIONS

`GET_COLLECTIONS` retrieves the complete current collection state from KOReader.

The protocol represents the response as:

```text
collection name -> book basenames
```

For example:

```text
{
    "fiction": [
        "Book A (123).epub",
        "Book B (456).epub"
    ],
    "empty_collection": []
}
```

Only the **basename** of each book is transmitted.

KOReader may internally store:

```text
/mnt/us/koreader/books/Book A (123).epub
```

but the protocol transmits:

```text
Book A (123).epub
```

The full filesystem path is therefore an internal KOReader detail, not part of the synchronization protocol.

Collection metadata is not transmitted.

### Why basenames are used

The basename is sufficient to identify a managed book because managed books are stored in KOReader's configured `inbox_dir`.

It also avoids making absolute or device-specific filesystem paths part of the protocol.

This is particularly important for unmanaged books, which may be stored outside `inbox_dir`.

### GET and the base state

Every successful GET establishes a new base.

The previous base is no longer the current KOReader synchronization reference.

Direct changes made in KOReader that appear in the new GET therefore become part of the new base.

Pending Calibre changes are then reapplied on top of that new base.

## Force GET

**Force GET** is used when KOReader may have changed independently of Calibre.

For example:

```text
KOReader / previous base:

fiction:
    A
    B

history:
    C
```

Suppose the user makes pending changes in Calibre:

```text
fiction:
    remove B

new_collection:
    create
    add D
```

While those changes are pending, the user creates a collection directly in KOReader:

```text
KOReader:

fiction:
    A
    B

history:
    C

kindle_collection:
    E
```

A Force GET replaces the previous base with this newly retrieved state.

The pending Calibre changes are then reapplied:

```text
Desired:

fiction:
    A

history:
    C

kindle_collection:
    E

new_collection:
    D
```

The directly created `kindle_collection` is preserved because it was part of the new KOReader base.

The pending Calibre changes are also preserved.

The Force GET itself does not send anything back to KOReader.

A later **Update KOReader** is required to apply the resulting desired state.

## UPDATE_COLLECTIONS

`UPDATE_COLLECTIONS` uses the desired Calibre state as the authoritative target for the memberships controlled by the plugin.

It can:

* Create collections that are present in the desired state but absent from KOReader.
* Create empty collections.
* Add missing managed book memberships.
* Remove unwanted managed book memberships.
* Remove collections that contain no unmanaged members when they are absent from the desired state.
* Preserve unmanaged memberships.
* Preserve mixed collections containing unmanaged members.
* Preserve collection metadata.
* Leave excluded collections untouched.

The plugin does not modify Calibre as part of the update operation.

## Collection removal

Collection removal depends on the members currently present in the KOReader collection.

### Collection containing only managed books

If:

```text
fiction:
    managed-A
    managed-B
```

is absent from the desired Calibre state, the collection can be removed:

```text
remove_collections:
    fiction
```

### Mixed collection

If:

```text
fiction:
    managed-A
    managed-B
    unmanaged-C
```

is absent from the desired Calibre state, the plugin removes only the managed memberships:

```text
remove:
    fiction:
        managed-A
        managed-B
```

The resulting collection remains:

```text
fiction:
    unmanaged-C
```

### Unmanaged-only collection

If:

```text
fiction:
    unmanaged-A
    unmanaged-B
```

the collection is left completely untouched.

The plugin does not remove either the memberships or the collection itself.

### Summary

```text
Collection absent from desired state
             │
             ▼
     ┌───────┴────────┐
     │                │
 no unmanaged      unmanaged
 members           members exist
     │                │
     ▼                ▼
remove collection   remove only
                    managed memberships
                    and preserve collection
```

This rule prevents the plugin from deleting content it does not manage.

## Adding memberships

For an `add` operation, the protocol contains only the book basename.

KOReader resolves it against the configured `inbox_dir`:

```text
basename
    │
    ▼
inbox_dir / basename
    │
    ▼
managed KOReader book
```

The target must exist as a regular file.

Book basenames received for additions are validated before being resolved against `inbox_dir`.

Absolute paths and paths that could escape the inbox directory are rejected.

## Removing memberships

For a `remove` operation, KOReader does **not** reconstruct the book path from the basename.

Instead, it examines the paths already stored in the collection and compares their basenames.

For example, a collection may internally contain:

```text
/some/path/Book A (123).epub
/mnt/us/koreader/books/Book B (456).epub
/other/path/Book C (789).epub
```

If the protocol requests:

```text
remove:
    Book B (456).epub
```

KOReader finds the actual stored path:

```text
/mnt/us/koreader/books/Book B (456).epub
```

and removes that actual collection entry.

This is important because an unmanaged book does not have to be located in `inbox_dir`.

## Empty collections

Empty collections are fully supported.

A collection with no books cannot be represented solely through a Calibre custom column because custom-column values belong to books.

The plugin therefore maintains empty collection names separately.

When an empty collection must be created on KOReader, `UPDATE_COLLECTIONS` uses:

```text
add_collections
```

For example:

```text
{
    "add_collections": [
        "empty_collection"
    ]
}
```

No book membership is required.

Empty KOReader collections retrieved by `GET_COLLECTIONS` are preserved in the Calibre-side synchronization state.

## KOReader-only collections

A collection that exists only on KOReader is not automatically protected simply because it was created there.

Its treatment depends on its members.

| KOReader-only collection  | Result during UPDATE                                     |
| ------------------------- | -------------------------------------------------------- |
| Only managed books        | Collection can be removed                                |
| Managed + unmanaged books | Managed memberships removed; unmanaged members preserved |
| Only unmanaged books      | Left untouched                                           |
| Excluded collection       | Completely untouched                                     |

If a KOReader collection should always remain outside synchronization, configure it as an **excluded collection**.

## Excluded collections

Excluded collections are completely outside the synchronization contract.

The plugin does not:

* Create them
* Remove them
* Add memberships
* Remove memberships
* Calculate membership differences for them

When a new KOReader state is retrieved, excluded collections are preserved independently of the Calibre desired state.

This allows collections maintained directly in KOReader to coexist with collections managed through Calibre.

## Calibre custom column

The plugin uses a Calibre custom column to represent collection membership.

Default configuration:

```text
Display name: KOReader Collections
Internal label: #koreader_collections
```

Each Calibre book contains the collection names associated with that book.

### Empty collections

A Calibre custom column cannot represent a collection containing zero books.

The plugin therefore stores empty collection names separately.

This distinguishes:

```text
collection does not exist
```

from:

```text
collection exists but contains no books
```

### Existing custom columns

If the configured column does not exist, the plugin creates it.

If a column with the configured name already exists but cannot be identified as belonging to this plugin, the plugin does not take ownership of it.

This prevents accidental modification of an unrelated Calibre custom column.

## Collection Grid

The collection Grid provides a book-oriented view of the desired collection state.

Rows represent Calibre books.

Columns represent collections.

The Grid can be used to:

* Add or remove book membership
* Create collections
* Remove collections
* Filter books
* Filter collections

Changes made in the Grid modify the desired Calibre state.

They are not sent to KOReader until **Update KOReader** is explicitly requested.

Clicking **Apply** saves the changes to Calibre only.

## Book resolution

The synchronization has two directions of book resolution.

### Calibre → KOReader

A Calibre book that cannot be resolved to a book on the connected KOReader device cannot contribute a device-side membership.

It is therefore ignored when constructing an `UPDATE_COLLECTIONS` operation.

Its Calibre collection membership is not removed.

### KOReader → Calibre

A KOReader book that cannot be resolved to a Calibre book is treated as unmanaged.

It is not imported as a Calibre book membership.

Its existing KOReader collection memberships are nevertheless preserved during updates.

This is what allows managed and unmanaged books to coexist in the same collection safely.

## No persistent collection-management snapshot

The plugin does not maintain a permanent historical snapshot of which KOReader collections or books it "owns".

The synchronization base is a **current synchronization reference**, not a permanent ownership database.

The model is:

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

The distinction between managed and unmanaged books is determined from the current Calibre/device state.

It is not maintained through a separate persistent "managed collections" snapshot.

## Synchronization rules

The following rules define the synchronization contract.

1. `GET_COLLECTIONS` retrieves the complete current KOReader collection state.
2. Collection membership is exchanged using **book basenames**, not filesystem paths.
3. Empty KOReader collections are included in GET.
4. A successful GET establishes a new KOReader base state.
5. The previous base is discarded as the current synchronization reference.
6. Direct KOReader changes present in the new GET become part of the new base.
7. Pending Calibre changes made since the previous base are reapplied to the new base.
8. The resulting state becomes the desired Calibre state.
9. GET never modifies KOReader.
10. The Grid represents the desired Calibre state.
11. **Apply** saves desired changes to Calibre only.
12. `UPDATE_COLLECTIONS` uses the desired Calibre state as its authoritative target.
13. Collections present in the desired state but absent from KOReader are created.
14. Empty desired collections are created.
15. Missing memberships of managed books are added.
16. Unwanted memberships of managed books are removed.
17. Unmanaged memberships are never removed by synchronization.
18. A collection absent from the desired state is removed only when it contains no unmanaged members.
19. A mixed collection keeps its unmanaged members and therefore remains present.
20. A collection containing only unmanaged books is left untouched.
21. A manually created KOReader collection has no special protection merely because it was created manually.
22. A manually created collection containing only managed books can therefore be removed if it is absent from the desired state.
23. Excluded collections are completely outside synchronization.
24. Collection metadata is never modified.
25. Collection order is never modified.
26. `coll_settings` and other KOReader-specific collection settings are never modified.
27. A Calibre book that cannot be resolved to the connected device is ignored when constructing device-side membership changes.
28. A KOReader book that cannot be resolved to Calibre is treated as unmanaged.
29. Connecting the device performs a GET/base refresh, not an UPDATE.
30. Force GET explicitly retrieves the current KOReader state and replaces the previous base.
31. `UPDATE_COLLECTIONS` does not implicitly perform a GET.
32. If KOReader may have changed directly since the last GET, Force GET should be used before updating if those changes should be incorporated.
33. If the desired state already matches the known managed KOReader state, no collection update is required.
34. After a successful UPDATE, the resulting desired managed state is known to match KOReader and can be used as the current synchronization base for the active session.

## Protocol

The collection synchronization protocol adds two operations to the Calibre/KOReader wireless connection.

| Operation            | Opcode | Direction          | Purpose                                                 |
| -------------------- | -----: | ------------------ | ------------------------------------------------------- |
| `GET_COLLECTIONS`    |   `21` | KOReader → Calibre | Retrieve the complete current KOReader collection state |
| `UPDATE_COLLECTIONS` |   `22` | Calibre → KOReader | Apply the desired Calibre collection state to KOReader  |

The opcodes are registered in Calibre's Smart Device App driver and implemented by KOReader's `calibre.koplugin`.

### GET_COLLECTIONS response

The response has the conceptual form:

```text
collection name -> book basenames
```

Example:

```text
{
    "fiction": [
        "Book A (123).epub",
        "Book B (456).epub"
    ],
    "empty_collection": []
}
```

Only basenames are transmitted.

The full paths used internally by KOReader are not transmitted.

Collection metadata is not transmitted.

### UPDATE_COLLECTIONS payload

The payload can contain four operations:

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

Example:

```text
{
    "add": {
        "fiction": [
            "Book A (123).epub"
        ]
    },
    "remove": {
        "history": [
            "Book B (456).epub"
        ]
    },
    "add_collections": [
        "new_collection"
    ],
    "remove_collections": [
        "old_collection"
    ]
}
```

Individual book memberships are always represented by basenames.

### Operation order

Collections requested through `remove_collections` are removed before collection additions and membership changes are processed.

This prevents a collection explicitly removed by Calibre from being recreated accidentally by a later membership operation.

### ADD semantics

For `add`, KOReader resolves the basename against `inbox_dir`.

Only regular files that pass the path validation are accepted.

### REMOVE semantics

For `remove`, KOReader searches the actual collection entries by basename and removes the matching stored path.

It does not construct a path from the basename.

This allows memberships for books stored outside `inbox_dir` to be removed safely.

### Collection-removal semantics

`remove_collections` is used only when the collection has no unmanaged members.

For a mixed collection, only the managed memberships are sent through `remove`.

For an unmanaged-only collection, no update is generated.

### Empty collections

`add_collections` allows an empty collection to be created without adding any books.

## Development

The plugin is developed as a normal Calibre plugin and can be tested independently from a physical KOReader device.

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
* Basename-based collection membership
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
* Managed and unmanaged books
* Mixed managed/unmanaged collections
* Preservation of unmanaged memberships
* Conditional collection removal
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
* Whether the affected collections contained managed, unmanaged, or mixed books
* Whether collections had been modified directly in KOReader
* Relevant Calibre/plugin logs when available

Please avoid sharing your Calibre library or personal book metadata unless it is necessary to reproduce the problem.

## License

KoCo is licensed under the MIT License.
See [LICENSE](LICENSE) for the full license text.

---

<p align="center">
  <img src="images/robtekkycorp.png" alt="RobtekkyCorp" width="220" />
</p>
