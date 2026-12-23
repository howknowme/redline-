using Redline.Input.Model;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;

namespace Redline.Input
{
    /// <summary>Connects the UI module to the generated asset instead of the package defaults.</summary>
    public static class UiInputBinder
    {
        public static void Bind(InputSystemUIInputModule module, InputActionAsset asset)
        {
            InputActionMap ui = asset.FindActionMap(ActionMaps.UI, true);
            module.UnassignActions();
            module.actionsAsset = asset;
            module.point = Reference(ui, ActionIds.Point);
            module.leftClick = Reference(ui, ActionIds.Click);
            module.scrollWheel = Reference(ui, ActionIds.Scroll);
            module.move = Reference(ui, ActionIds.Navigate);
            module.submit = Reference(ui, ActionIds.Submit);
            module.cancel = Reference(ui, ActionIds.Cancel);
            module.deselectOnBackgroundClick = false;
        }

        private static InputActionReference Reference(InputActionMap map, string id) =>
            InputActionReference.Create(map.FindAction(id, true));
    }
}
