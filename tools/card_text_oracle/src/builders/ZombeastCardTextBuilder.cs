public class ZombeastCardTextBuilder : ModularEntityCardTextBuilder
{
	protected override string BuildFormattedText(Entity entity)
	{
		GetPowersText(entity, out var power, out var power2);
		RemoveConflictingTags(ref power);
		RemoveConflictingTags(ref power2);
		return string.Format(GetRawCardTextInHandForCardBeingBuilt(entity), power, power2);
	}

	public override string GetRawCardTextInHandForCardBeingBuilt(Entity ent)
	{
		GetPowersText(ent, out var power, out var _);
		if (string.IsNullOrEmpty(power))
		{
			return "{1}";
		}
		string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand("ICC_828t");
		if (string.IsNullOrEmpty(rawCardTextInHand))
		{
			Log.All.PrintError("ZombeastCardTextBuilder.GetRawCardTextInHandForCardBeingBuilt: Could not find card text for ICC_828t.");
			return "{0}\n{1}";
		}
		return rawCardTextInHand;
	}

	private void RemoveConflictingTags(ref string power)
	{
		int length = power.Length;
		string oldValue = new string(new char[3] { '[', 'x', ']' });
		power = power.Replace(oldValue, "");
		if (power.Length != length)
		{
			power = power.Replace('\n', ' ');
		}
	}
}
