import { buildOnChange, getEditorValues } from "@azure/api-management-custom-widgets-tools";
import { Values } from "./values";

const onChange = buildOnChange<Values>();
const input = document.getElementById("registryApiUrl") as HTMLInputElement;
input.value = getEditorValues<Values>().registryApiUrl || "";
input.addEventListener("change", () => onChange({ registryApiUrl: input.value.trim() }));
