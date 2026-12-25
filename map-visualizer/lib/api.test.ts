import assert from "node:assert/strict";

import {
  adventureIdFromSearch,
  checkIdFromSearch,
  queryValuesFromSearch,
} from "./api";

assert.deepEqual(queryValuesFromSearch("?check=sacred_flame", "check"), [
  "sacred_flame",
]);
assert.deepEqual(
  queryValuesFromSearch("?check%3Dsacred_flame", "check"),
  ["sacred_flame"],
);
assert.equal(checkIdFromSearch("?check=sacred_flame"), "sacred_flame");
assert.equal(checkIdFromSearch("?check%3Dsacred_flame"), "sacred_flame");
assert.equal(checkIdFromSearch("?check%3Dsacred_flame="), "sacred_flame");
assert.equal(checkIdFromSearch("?check=%3Dsacred_flame"), "sacred_flame");
assert.equal(checkIdFromSearch("?check=Sacred-Flame"), "sacred_flame");
assert.equal(checkIdFromSearch("?pose=attack"), null);
assert.equal(checkIdFromSearch("?adventure=drowned_mill"), null);

assert.equal(
  adventureIdFromSearch("?adventure%3Ddrowned_mill"),
  "drowned_mill",
);
assert.equal(
  adventureIdFromSearch("?adventure=%3DDrowned_mill"),
  "drowned_mill",
);
assert.equal(adventureIdFromSearch("?adventure=hollowbeck"), "hollowbeck");
assert.equal(
  adventureIdFromSearch("?adventure=Hollowbeck_Digging"),
  "hollowbeck",
);
assert.equal(adventureIdFromSearch("?adventure=%3Dhollowbeck"), "hollowbeck");

console.log("api search parsing ok");
