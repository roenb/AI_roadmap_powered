import { encryptData, decryptData, generateKey } from "../secureStorage";

test("should encrypt and decrypt JSON object correctly", async () => {
  const key = await generateKey();
  const data = { name: "test", value: 42 };
  const encrypted = await encryptData(data, key);
  const decrypted = await decryptData(encrypted, key);
  expect(decrypted).toEqual(data);
});

test("should fail on tampered ciphertext", async () => {
  const key = await generateKey();
  const badData =
    '{"iv":[1,2,3,4,5,6,7,8,9,10,11,12],"data":[9,9,9,9,9,9,9,9,9,9,9,9,9,9,9,9]}';
  const result = await decryptData(badData, key);
  expect(result).toBeNull();
});

test("should handle non-JSON string gracefully", async () => {
  const key = await generateKey();
  const nonJsonData = "this is not json";
  const result = await decryptData(nonJsonData, key);
  expect(result).toBeNull();
});

test("should handle malformed JSON for iv/data gracefully", async () => {
  const key = await generateKey();
  const malformedJson = '{"iv":"not an array","data":[1,2,3]}';
  const result = await decryptData(malformedJson, key);
  expect(result).toBeNull();
});

test("should handle decryption failure without clearing data (caller decides)", async () => {
  const key = await generateKey();
  const testKey = "userSubscription";
  localStorage.setItem(testKey, "invalid-encrypted-blob");

  const result = await decryptData(
    localStorage.getItem(testKey) as string,
    key,
  );

  expect(result).toBeNull();
  expect(localStorage.getItem(testKey)).not.toBeNull();
});
