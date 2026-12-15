# dash-activitypub

dash-activitypub is a docset for [Dash](https://kapeli.com/dash) with the specs around ActivityPub:

* the W3C specifications [ActivityPub](https://www.w3.org/TR/activitypub/) (1.0 and the 1.1 draft), [Activity Streams 2.0](https://www.w3.org/TR/activitystreams-core/) and [Activity Vocabulary](https://www.w3.org/TR/activitystreams-vocabulary/)
* the documents of the [Social Web Incubator Community Group](https://swicg.io/) (SocialCG)
* all [Fediverse Enhancement Proposals](https://codeberg.org/fediverse/fep) (FEPs)

## Installing

Open the preferences of Dash, switch to `Downloads`, click `+` and enter the feed URL
`https://raw.githubusercontent.com/pfefferle/dash-activitypub/main/ActivityPub.xml`.

The feed is available after the first release.

## Build

The build needs git and Python 3 with the packages from `requirements.txt` (`$ pip install -r requirements.txt`).

`$ ./build.py` downloads the specs to `cache`, generates `ActivityPub.docset` and packs `ActivityPub.tgz`. With `--cached` it uses the specs of the last download.

The W3C and SocialCG documents are listed in `specs.json`, new FEPs are added automatically.

## Release

Run the "Release docset" workflow on the `main` branch and enter the new version. It builds the docset from the latest specs, creates the GitHub release and updates `ActivityPub.xml`, so that Dash offers the update. On any other branch, the workflow only builds the docset and attaches it to the run.

## Licenses

The specs are published under the licenses of their authors, see the individual documents. The FEPs are [CC0](https://codeberg.org/fediverse/fep/src/branch/main/LICENSE). The icon is the [ActivityPub logo](https://github.com/swicg/activitypub.rocks) by mray, [CC0](https://creativecommons.org/publicdomain/zero/1.0/).
