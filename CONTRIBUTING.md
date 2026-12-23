# Contributing

You do not need to write code. The most useful things you can do are to correct a card of a study you know, to send a design that gets an unfair score, and to argue with a rule.

No GitHub account? Score your study on the website, download the card and send it with the source to [info@ani.ai](mailto:info@ani.ai).

## Add or correct a study

1. Copy a card in `studies/`, or run `anibench draft NCT...` for a registered trial.
2. Fill it in from the publication. [Study cards](docs/STUDY_CARDS.md) explains each field and grade.
3. Run `anibench validate studies/your-study.json`.
4. Run `make build`, commit the changed files and open a pull request with the source for every number.

Never add data about individual people, participant codes or unpublished results without the study team's written permission.

## Change the method

The method changes only with a reason that anyone can check. To change it, open an issue first and say what is wrong, ideally with a made-up study that scores too high or too low. An accepted change needs:

- a test that fails before the change and passes after it
- the same change in `src/anibench/engine.py` and `site/engine.mjs`
- an entry under "Changes since 21 December" in [METHOD.md](docs/METHOD.md), with the effect on ranked studies

"My study should rank higher" is not a reason. A missing fact with a source is.

## Become a co-author

Authorship follows the [ICMJE rules](https://www.icmje.org/recommendations/browse/roles-and-responsibilities/defining-the-role-of-authors-and-contributors.html): a real contribution to the work, writing or critical review, approval of the final version, and responsibility for it. Everyone else who helps is thanked by name, if they wish. Authors list the studies they work on that appear in the ranking.

By contributing you agree that your code is published under Apache-2.0 and your cards and text under CC BY 4.0.

## Set up

```bash
make setup
```
```bash
make test
```

## Who decides

Bruno Balen maintains AniBench at ANI Biome. ANI runs some of the studies it scores, so two rules apply to ANI studies: they follow the same rules as every other study, and neither the method nor the website may name a study or sponsor in its code. A test checks this.
