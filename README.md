# KOReader Collections (KoCo)

**KOReader Collections** (short name: **KoCo**) is a Calibre plugin that synchronizes book membership in Calibre collections with [KOReader](https://koreader.rocks/).

> ⚠️ **Beta software — v0.1.0**
>
> KoCo is currently beta software. It may contain bugs, unexpected behavior, or other issues. Use it at your own risk and keep appropriate backups of your Calibre library and KOReader data.

---

## What does KoCo do?

KoCo synchronizes the collection membership of books between:

- Calibre, using the `#koreader_collections` custom column.
- KOReader, using its `collection.lua` file.

The intended workflow is:

```text
Calibre
   │
   │  #koreader_collections
   ▼
KOReader Collections (KoCo)
   │
   │  collection.lua
   ▼
KOReader
```

KoCo is designed specifically to synchronize **collection membership**.

It does **not** attempt to synchronize arbitrary collection metadata.

In particular, KoCo does not modify or delete collection metadata such as the collection-level `or
der` setting.

Existing book-level `order` values are preserved when modifying existing collections.

Manual KOReader collections that are empty are preserved and are never automatically deleted by KoCo.

---

## Beta status

This is an early public release.

Although KoCo includes automated tests and has been tested with a real Kindle/KOReader setup, it should still be considered **beta software**.

Unexpected situations may occur depending on:

- the Calibre version and database state;
- the KOReader version;
- the contents and structure of `collection.lua`;
- existing custom columns;
- unusual book filenames or metadata;
- other plugins or modifications installed on the device.

Do not rely on KoCo as your only copy of important data.

---

## Disclaimer

KoCo is provided **as-is, without warranty of any kind**, to the maximum extent permitted by applicable law.

The author assumes no responsibility for:

- loss or corruption of data;
- incorrect collection assignments;
- damage to `collection.lua`;
- damage to a Calibre library or database;
- malfunction of Calibre, KOReader, or the Kindle device;
- any other direct or indirect consequences resulting from the use of this plugin.

You are responsible for maintaining appropriate backups before using KoCo.

By using KoCo, you acknowledge and accept these risks.

---

## Recovery

KoCo takes several precautions before modifying `collection.lua`.

Before writing a changed `collection.lua`, KoCo creates a backup and maintains up to five rotating backups:

```text
collection.lua.calibre-plugin.1
collection.lua.calibre-plugin.2
collection.lua.calibre-plugin.3
collection.lua.calibre-plugin.4
collection.lua.calibre-plugin.5
```

The `.1` file is always the most recent backup.

Before considering a write successful, KoCo reads the file back from the device and verifies that its contents exactly match the data that was written.

If verification of a new `collection.lua` fails, KoCo automatically restores the most recent backup.

### Manual recovery

If manual recovery is ever necessary, restore the most recent backup:

```text
collection.lua.calibre-plugin.1
```

over:

```text
collection.lua
```

on the KOReader device.

In other words:

```text
collection.lua.calibre-plugin.1
        ↓
collection.lua
```

After restoring the file, restart KOReader before attempting another synchronization.

When performing manual recovery, make sure KOReader is not simultaneously modifying the collection file.

KoCo's automatic backup mechanism is an additional safety measure, **not a replacement for your own backups**.

---

## Requirements

KoCo requires:

- Calibre
- KOReader
- A device on which KOReader stores its collections in `collection.lua`

KoCo is intended for use with a KOReader installation where the Calibre plugin can access the device through Calibre's device connection.

No host-specific filesystem path is required by the plugin.

---

## Tested environment

The current beta release has been tested on the following setup:

| Component | Tested version |
|---|---|
| Operating system | CachyOS |
| Linux kernel | 7.2.2-1-cachyos |
| Calibre | 9.14 |
| Kindle | PW 6th generation, firmware 5.12.2.2 |
| KOReader | v2026.07.2 |

The plugin has been tested with a real Kindle device using the versions listed above.

This does **not** imply that these are the only supported versions, nor does it guarantee compatibility with other versions or devices.

### Platform support

The current release has been tested only on Linux:

- **Linux:** Tested on CachyOS with the versions listed above.
- **Windows:** Not yet tested. Windows support will be tested before considering it validated.
- **macOS:** Not currently testable by the author, so macOS compatibility has not been verified.

Compatibility with platforms other than the tested Linux environment should therefore be considered **unverified** in this beta release.

---

## Installation

Install the plugin through Calibre's plugin installation mechanism using the supplied plugin ZIP.

After installation, connect the KOReader device through Calibre and run **KOReader Collections**.

### First installation

The first installation is intentionally performed in two phases.

During these two phases, **the collections currently stored in KOReader on the device are used as the initial source of truth**.

This is a deliberate exception to the normal synchronization model. Once initialization has been completed, **Calibre becomes the source of truth for collection membership**.

#### Phase 1

On the first run, KoCo:

1. Reads the collections currently present in KOReader on the device.
2. Creates the Calibre custom column with the internal lookup name:

   ```text
   #koreader_collections
   ```

3. Records the collections that KoCo will manage.
4. Stops and asks you to restart Calibre completely.

This restart is required so that Calibre reloads its database metadata and recognizes the newly created custom column.

No collection membership is changed in KOReader during this phase.

#### Phase 2

After restarting Calibre and reconnecting the device, run KoCo again.

KoCo then uses the **current KOReader collection membership on the device** to initialize the new Calibre column.

It:

1. Reads the existing KOReader collection membership.
2. Resolves books that can be matched to Calibre.
3. Initializes `#koreader_collections` with those existing collection memberships.
4. Marks the initial synchronization state as initialized.

No synchronization diff is applied to KOReader during this phase.

#### After initialization

Once Phase 2 has completed, the synchronization model changes:

**Calibre becomes the source of truth for collection membership.**

From this point onward, changes made to the `#koreader_collections` column in Calibre are reflected in KOReader on the device the next time KoCo synchronizes.

The normal direction of synchronization is therefore:

```text
Calibre
#koreader_collections
        │
        │ collection membership
        ▼
      KoCo
        │
        ▼
KOReader on device
```

Changes made directly to collection membership in KOReader are **not treated as the source of truth** after initialization.

This does not mean that KoCo takes ownership of all KOReader collection metadata. Its scope remains limited to **book membership in collections**. Collection metadata such as collection-level `order` is preserved.

---

## Calibre custom column

KoCo uses this **fixed internal lookup name**:

```text
#koreader_collections
```

The internal lookup name is not configurable.

The visible Calibre column heading **is configurable** from the plugin settings.

The default heading is:

```text
KOReader Collections
```

For example, it can be changed to:

```text
Colecciones de KOReader
```

The visible heading may change, but the internal lookup name remains:

```text
#koreader_collections
```

### Existing column with the same lookup name

KoCo does not silently take ownership of an existing `#koreader_collections` column.

If that lookup name already exists and KoCo cannot establish that it belongs to an existing KoCo installation, the synchronization is stopped and the user is asked to resolve the conflict.

This is intentional: silently reusing an unrelated custom column could corrupt user data.

Existing KoCo installations can be recognized through the managed collection state stored on the KOReader device.

---

## Configuration

The plugin settings currently provide:

### Calibre column heading

The visible name of the `#koreader_collections` custom column.

Default:

```text
KOReader Collections
```

### KOReader collections to ignore

Collections listed here are excluded from synchronization.

Excluded collections are not imported into Calibre and are not used when generating synchronization changes.

---

## How synchronization works

KoCo compares:

- collection membership stored in Calibre;
- collection membership stored in KOReader.

The synchronization changes only the books associated with collections.

For existing collections, KoCo preserves their existing metadata and formatting as much as possible.

In particular:

- collection-level `order` metadata is preserved;
- existing book-level `order` values are preserved;
- empty manual KOReader collections are preserved;
- collections are not removed simply because they are absent from Calibre.

KoCo may add or remove individual book memberships as required by the synchronization.

---

## Multiple collections

A book may belong to more than one collection.

KoCo preserves and synchronizes multiple collection memberships rather than assuming that each book can belong to only one collection.

---

## Backups and changes

KoCo does not rewrite `collection.lua` when there are no changes to apply.

If there is a synchronization change:

1. the current `collection.lua` is backed up;
2. the new content is generated in memory;
3. the new file is written to the device;
4. the written file is read back and verified;
5. only after successful verification is the managed collection state updated.

If the write verification fails, KoCo restores the previous backup.

---

## Debugging

KoCo includes diagnostic output intended to help investigate problems.

When reporting an issue, include:

- the Calibre version;
- the KOReader version;
- the device model;
- the KoCo version;
- the relevant Calibre/KoCo diagnostic output;
- a description of what happened.

Do not upload private books, personal metadata, or other sensitive information to an issue unless it is necessary.

---

## Demo

A short demonstration of the typical KoCo workflow will be added here.

The planned demonstration will show:

1. the collections currently visible in KOReader;
2. the corresponding collection information in Calibre;
3. a synchronization performed with KoCo;
4. the resulting collections on KOReader.

---

## Support and donations

KoCo is free software developed as an independent project.

If you find the plugin useful and would like to support its development, you can donate through the project's donation page:

**[Support KoCo](DONATION_URL_TO_BE_ADDED)**

Donations are completely optional and do not affect the functionality or licensing of the software.

---

## License

KOReader Collections (KoCo) is free software released under the:

**GNU General Public License v3.0 or later (GPL-3.0-or-later).**

See the [`LICENSE`](LICENSE) file for the complete license text.

---

## Contributing

Bug reports, testing feedback, and improvements are welcome.

Because KoCo is beta software, reports describing unexpected collection changes, synchronization problems, or recovery situations are particularly useful.

Before submitting an issue, please make sure that:

- your important data is backed up;
- you are using the latest available KoCo release;
- you can provide enough information to reproduce the problem.

---

## Version

Current version:

```text
0.1.0
```

**Status:** Beta
